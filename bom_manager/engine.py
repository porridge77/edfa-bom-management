"""Fixed BOM checks and finite-supply, order-priority MRP.

No spreadsheet formulas, external services or third-party dependencies are used.
Quantities use Decimal; EA replenishment rounds up, continuous units use 6 decimals.
"""
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING
import hashlib
import json
from pathlib import Path

TABLES = {
    "materials": "material_id", "boms": "bom_id", "bom_lines": "line_id",
    "inventory": "lot_id", "allocations": "allocation_id",
    "purchase_orders": "po_line_id", "production_orders": "order_id", "approvals": "approval_id",
}
CATEGORIES = ("structure_errors", "version_conflicts", "net_shortages", "pending_approvals")
SCHEMA = {
    "materials": {"name": str, "category": str, "uom": str, "make_buy": str, "status": str,
                  "released_revisions": list, "safety_stock_qty": "nonnegative", "lead_time_days": "integer"},
    "boms": {"material_id": str, "revision": str, "status": str, "effective_from": "date", "effective_to": "optional_date"},
    "bom_lines": {"bom_id": str, "position": "integer", "component_id": str,
                  "component_revision": str, "qty_per": "number", "uom": str, "scrap_rate": "number"},
    "inventory": {"material_id": str, "revision": str, "quantity": "nonnegative", "uom": str,
                  "status": str, "received_date": "date", "warehouse": str},
    "allocations": {"lot_id": str, "order_id": str, "quantity": "positive", "status": str},
    "purchase_orders": {"material_id": str, "revision": str, "ordered_qty": "nonnegative",
                        "received_qty": "nonnegative", "cancelled_qty": "nonnegative",
                        "expected_date": "date", "status": str, "uom": str, "supplier": str},
    "production_orders": {"material_id": str, "revision": str, "quantity": "positive",
                          "due_date": "date", "priority": "integer", "status": str, "customer": str},
    "approvals": {"entity_type": str, "entity_id": str, "status": str, "owner": str,
                  "submitted_date": "date", "due_date": "date", "reason": str},
}
ENUMS = {
    ("materials", "make_buy"): {"MAKE", "BUY"},
    ("materials", "status"): {"ACTIVE", "PENDING", "OBSOLETE"},
    ("materials", "uom"): {"EA", "M", "G"},
    ("boms", "status"): {"RELEASED", "DRAFT", "OBSOLETE"},
    ("inventory", "status"): {"AVAILABLE", "QUALITY_HOLD", "BLOCKED"},
    ("allocations", "status"): {"ACTIVE", "RELEASED"},
    ("purchase_orders", "status"): {"CONFIRMED", "PENDING_APPROVAL", "CANCELLED", "CLOSED"},
    ("production_orders", "status"): {"RELEASED", "DRAFT", "CANCELLED"},
    ("approvals", "entity_type"): {"BOM", "MATERIAL", "PO"},
    ("approvals", "status"): {"PENDING", "APPROVED", "REJECTED"},
}


def dec(value):
    return Decimal(str(value))


def number(value):
    return float(value.quantize(Decimal("0.000001")))


def quantity(value, uom):
    return value.quantize(Decimal(1) if uom == "EA" else Decimal("0.000001"), rounding=ROUND_CEILING)


def load_project(root):
    root = Path(root)
    def reject_constant(value):
        raise ValueError(f"JSON不允许非有限数值：{value}")
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=reject_constant)
    data = {name: read(root / "data" / f"{name}.json") for name in TABLES}
    config = read(root / "config.json")
    rules = read(root / "rules.json")
    return data, config, rules


class Engine:
    def __init__(self, data, config, rules):
        self.data, self.config, self.rules = data, config, rules
        self.as_of = date.fromisoformat(config["as_of_date"])
        if config.get("rule_version") != "EDFA-1.0":
            raise ValueError("此引擎仅支持规则版本 EDFA-1.0")
        if config.get("allocation_policy") != "PRIORITY_THEN_DUE_DATE" or config.get("quantity_precision") != 6:
            raise ValueError("固定策略须为 PRIORITY_THEN_DUE_DATE，精度须为 6")
        self.result = {key: [] for key in CATEGORIES}
        self.result.update(mrp_details=[], supply_ledger=[], supply_snapshot=[], excluded_supply=[], order_status=[])
        self.seen = set()
        self.bad_boms, self.bad_lots, self.bad_pos = set(), set(), set()
        self.lines = defaultdict(list)

    def issue(self, rule, entity_type, entity_id, detail, suggestion, **extra):
        category = "structure_errors" if rule.startswith("S") else "version_conflicts"
        signature = f"{rule}|{entity_type}|{entity_id}|{detail}|{extra.get('order_id', '')}"
        if signature in self.seen:
            return
        self.seen.add(signature)
        self.result[category].append(dict(issue_id=hashlib.sha1(signature.encode()).hexdigest()[:12],
            rule_id=rule, severity="WARNING" if rule == "V004" else "ERROR",
            entity_type=entity_type, entity_id=entity_id, detail=detail, suggestion=suggestion, **extra))

    def validate_schema(self):
        okay = True
        for table, key in TABLES.items():
            rows = self.data.get(table)
            if not isinstance(rows, list):
                self.issue("S001", table, "TABLE", "数据表必须是JSON数组", "恢复表结构")
                okay = False
                continue
            identifiers = set()
            for index, row in enumerate(rows):
                ident = row.get(key, f"row:{index + 1}") if isinstance(row, dict) else f"row:{index + 1}"
                errors = []
                if not isinstance(row, dict):
                    errors.append("记录必须为对象")
                else:
                    if not isinstance(row.get(key), str) or not row[key].strip():
                        errors.append(f"{key}必须为非空文本")
                    elif row[key] in identifiers:
                        errors.append(f"{key}重复")
                    else:
                        identifiers.add(row[key])
                    for field, kind in SCHEMA[table].items():
                        value = row.get(field)
                        try:
                            if kind is str and (not isinstance(value, str) or not value.strip()):
                                raise ValueError()
                            if kind is list and (not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value) or len(value) != len(set(value))):
                                raise ValueError()
                            if kind in ("date", "optional_date"):
                                if value is not None or kind == "date":
                                    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                                        raise ValueError()
                            if kind in ("number", "positive", "nonnegative", "integer"):
                                if isinstance(value, bool) or not isinstance(value, (int, float)):
                                    raise ValueError()
                                numeric = dec(value)
                                if not numeric.is_finite() or (kind == "positive" and numeric <= 0) or (kind == "nonnegative" and numeric < 0) or (kind == "integer" and (numeric < 0 or numeric != numeric.to_integral_value())):
                                    raise ValueError()
                            allowed = ENUMS.get((table, field))
                            if allowed and value not in allowed:
                                raise ValueError()
                        except (ValueError, TypeError, InvalidOperation):
                            errors.append(f"{field}格式或范围无效")
                if errors:
                    okay = False
                    self.issue("S001", table, str(ident), "；".join(errors), "按 docs/数据字典.md 修复输入，所有缺料计算已暂停")
        return okay

    def valid_material(self, material, revision):
        return material is not None and material["status"] == "ACTIVE" and revision in material["released_revisions"]

    def structural_checks(self):
        self.mats = {r["material_id"]: r for r in self.data["materials"]}
        self.boms = {r["bom_id"]: r for r in self.data["boms"]}
        self.lots = {r["lot_id"]: r for r in self.data["inventory"]}
        positions = set()
        for m in self.mats.values():
            if m["uom"] == "EA" and dec(m["safety_stock_qty"]) % 1:
                self.issue("S003", "MATERIAL", m["material_id"], "EA安全库存数量必须为整数", "修复主数据安全库存")
                # An invalid driver pauses all planning instead of truncating it.
                self.invalid_driver = True
        for b in self.boms.values():
            m = self.mats.get(b["material_id"])
            if not m or m["make_buy"] != "MAKE":
                self.issue("S002", "BOM", b["bom_id"], "父件不存在或不是自制件", "核对父件主数据")
                self.bad_boms.add(b["bom_id"])
            if b["effective_to"] and b["effective_to"] < b["effective_from"]:
                self.issue("S001", "BOM", b["bom_id"], "生效结束日早于开始日", "修复生效区间")
                self.bad_boms.add(b["bom_id"])
            if b["status"] == "RELEASED" and not self.valid_material(m, b["revision"]):
                self.issue("V002", "BOM", b["bom_id"], "父件状态或BOM版本未准入", "完成物料与版本发布")
                self.bad_boms.add(b["bom_id"])
        for row in self.data["bom_lines"]:
            bid = row["bom_id"]
            if bid not in self.boms:
                self.issue("S002", "BOM_LINE", row["line_id"], "行所属BOM不存在", "修复BOM引用")
                continue
            self.lines[bid].append(row)
            m = self.mats.get(row["component_id"])
            if not m:
                self.issue("S002", "BOM_LINE", row["line_id"], "子件不在物料主数据中", "建立主数据或替换正确物料", bom_id=bid)
                self.bad_boms.add(bid)
            reasons = []
            if dec(row["qty_per"]) <= 0:
                reasons.append("单耗必须大于0")
            if not 0 <= dec(row["scrap_rate"]) < 1:
                reasons.append("损耗率必须在[0,1)")
            if m and row["uom"] != m["uom"]:
                reasons.append("行单位与主数据不同")
            if m and m["uom"] == "EA" and dec(row["qty_per"]) % 1:
                reasons.append("EA单耗必须为整数")
            if reasons:
                self.issue("S003", "BOM_LINE", row["line_id"], "；".join(reasons), "修复用量、损耗或单位；不自动换算", bom_id=bid)
                self.bad_boms.add(bid)
            if (bid, row["position"]) in positions:
                self.issue("S004", "BOM_LINE", row["line_id"], f"BOM位号 {row['position']} 重复", "为每行分配唯一位号", bom_id=bid)
                self.bad_boms.add(bid)
            positions.add((bid, row["position"]))
            if m and not self.valid_material(m, row["component_revision"]):
                self.issue("V002", "BOM_LINE", row["line_id"], "组件状态或指定版本未准入", "完成准入审批并发布正确版本", bom_id=bid, material_id=m["material_id"])
                self.bad_boms.add(bid)
        for bid in self.boms:
            if not self.lines[bid]:
                self.issue("S006", "BOM", bid, "BOM没有子件行", "补齐BOM明细")
                self.bad_boms.add(bid)
        released = [b for b in self.boms.values() if b["status"] == "RELEASED"]
        for i, left in enumerate(released):
            for right in released[i+1:]:
                if (left["material_id"], left["revision"]) != (right["material_id"], right["revision"]):
                    continue
                if max(left["effective_from"], right["effective_from"]) <= min(left["effective_to"] or "9999-12-31", right["effective_to"] or "9999-12-31"):
                    self.issue("V001", "BOM", left["bom_id"], f"与 {right['bom_id']} 的已发布生效区间重叠", "保留唯一有效区间或正式升版", related_id=right["bom_id"])
        self.check_cycles()
        self.check_supply()

    def check_cycles(self):
        edges = defaultdict(list)
        for bid, lines in self.lines.items():
            b = self.boms.get(bid)
            if b:
                for line in lines:
                    edges[(b["material_id"], b["revision"])].append(((line["component_id"], line["component_revision"]), bid))
        done, stack, path_boms = set(), [], []
        def visit(node):
            if node in done:
                return
            stack.append(node)
            for target, bid in edges[node]:
                if target in stack:
                    start = stack.index(target)
                    cycle_boms = path_boms[start:] + [bid]
                    self.bad_boms.update(cycle_boms)
                    chain = " → ".join(f"{m}@{v}" for m, v in stack[start:] + [target])
                    self.issue("S005", "BOM", bid, f"检测到循环：{chain}", "解除自引用或间接循环")
                else:
                    path_boms.append(bid)
                    visit(target)
                    path_boms.pop()
            stack.pop()
            done.add(node)
        for node in list(edges):
            visit(node)

    def exclude(self, source_type, source_id, material_id, qty, reason):
        self.result["excluded_supply"].append(dict(source_type=source_type, source_id=source_id,
            material_id=material_id, quantity=number(max(Decimal(0), qty)), reason=reason))

    def check_supply(self):
        for lot in self.data["inventory"]:
            m = self.mats.get(lot["material_id"])
            if not m or lot["uom"] != m["uom"] or (m["uom"] == "EA" and dec(lot["quantity"]) % 1):
                self.issue("S007", "LOT", lot["lot_id"], "库存物料、单位或EA数量无效", "核对库存来源")
                self.bad_lots.add(lot["lot_id"])
            if m and not self.valid_material(m, lot["revision"]):
                self.issue("V004", "LOT", lot["lot_id"], "库存版本或物料状态未准入，已隔离", "执行正式版本转换或处置")
                self.bad_lots.add(lot["lot_id"])
        reserved = defaultdict(Decimal)
        order_ids = {o["order_id"] for o in self.data["production_orders"]}
        for a in self.data["allocations"]:
            lot = self.lots.get(a["lot_id"])
            m = self.mats.get(lot["material_id"]) if lot else None
            if not lot or (m and m["uom"] == "EA" and dec(a["quantity"]) % 1):
                self.issue("S007", "ALLOCATION", a["allocation_id"], "预留批次不存在或EA数量非整数", "核对预留批次和数量")
                if lot:
                    self.bad_lots.add(lot["lot_id"])
            elif a["status"] == "ACTIVE":
                reserved[a["lot_id"]] += dec(a["quantity"])
                if a["order_id"] not in order_ids and not a["order_id"].startswith("EXT-"):
                    self.issue("S007", "ALLOCATION", a["allocation_id"], "预留工单不存在，且不是EXT-外部需求", "核对工单编号；整批先禁用")
                    self.bad_lots.add(a["lot_id"])
        for lot_id, amount in reserved.items():
            if amount > dec(self.lots[lot_id]["quantity"]):
                self.issue("S007", "LOT", lot_id, "有效预留合计超过批次数量，整批禁用", "解除超额预留后重跑")
                self.bad_lots.add(lot_id)
        for p in self.data["purchase_orders"]:
            m = self.mats.get(p["material_id"])
            if not m or p["uom"] != m["uom"] or dec(p["received_qty"]) + dec(p["cancelled_qty"]) > dec(p["ordered_qty"]) or (m["uom"] == "EA" and any(dec(p[k]) % 1 for k in ("ordered_qty", "received_qty", "cancelled_qty"))):
                self.issue("S007", "PO", p["po_line_id"], "采购物料、单位或数量勾稽无效", "核对订单、已收和取消数量")
                self.bad_pos.add(p["po_line_id"])
            if m and not self.valid_material(m, p["revision"]):
                self.issue("V004", "PO", p["po_line_id"], "采购版本或物料状态未准入，已隔离", "按批准版本修订采购")
                self.bad_pos.add(p["po_line_id"])

    def select_bom(self, code, rev, due):
        return [b for b in self.boms.values() if b["material_id"] == code and b["revision"] == rev
                and b["status"] == "RELEASED" and b["effective_from"] <= due
                and (not b["effective_to"] or due <= b["effective_to"])]

    def validate_order(self, order):
        selected, reasons, seen = {}, [], set()
        def visit(code, rev, depth=0):
            if (code, rev) in seen:
                return
            seen.add((code, rev))
            if depth > 100:
                reasons.append("BOM深度超过100层")
                self.issue("S006", "ORDER", order["order_id"], "BOM深度超过100层", "核对异常层级", order_id=order["order_id"])
                return
            m = self.mats.get(code)
            if not self.valid_material(m, rev):
                reasons.append(f"{code}@{rev} 未准入")
                self.issue("V003", "ORDER", order["order_id"], f"{code}@{rev} 物料或版本未准入", "先完成准入或升版", order_id=order["order_id"])
                return
            if m["make_buy"] == "BUY":
                return
            candidates = self.select_bom(code, rev, order["due_date"])
            if len(candidates) != 1:
                reasons.append(f"{code}@{rev} 有效BOM数量为{len(candidates)}")
                rule = "V003" if candidates or any(b["material_id"] == code for b in self.boms.values()) else "S006"
                self.issue(rule, "ORDER", order["order_id"], f"{code}@{rev} 在需求日有效BOM数量为 {len(candidates)}", "确保指定版本存在唯一已发布且生效的BOM", order_id=order["order_id"])
                return
            b = candidates[0]
            if b["bom_id"] in self.bad_boms:
                reasons.append(f"{b['bom_id']} 存在结构或版本错误")
                return
            selected[(code, rev)] = b["bom_id"]
            for line in self.lines[b["bom_id"]]:
                visit(line["component_id"], line["component_revision"], depth + 1)
        if order["due_date"] < self.config["as_of_date"]:
            reasons.append("需求日早于快照日，请重排工单日期")
            self.issue("S001", "ORDER", order["order_id"], "需求日早于快照日，无法用当前快照重建历史可用量", "重排工单日期或切换历史快照", order_id=order["order_id"])
        if order["material_id"] in self.mats and self.mats[order["material_id"]]["uom"] == "EA" and dec(order["quantity"]) % 1:
            reasons.append("EA工单数量非整数")
            self.issue("S003", "ORDER", order["order_id"], "EA工单数量非整数", "修复数量", order_id=order["order_id"])
        visit(order["material_id"], order["revision"])
        return selected, reasons

    def approval_checks(self):
        targets = {"BOM": self.boms, "MATERIAL": self.mats,
                   "PO": {p["po_line_id"]: p for p in self.data["purchase_orders"]}}
        pending_keys = set()
        for a in self.data["approvals"]:
            if a["entity_id"] not in targets[a["entity_type"]]:
                self.issue("S002", "APPROVAL", a["approval_id"], "审批对象不存在", "修复审批对象引用")
            if a["submitted_date"] > a["due_date"]:
                self.issue("S001", "APPROVAL", a["approval_id"], "审批截止日早于提交日", "修复审批日期")
            if a["status"] == "PENDING":
                pending_keys.add((a["entity_type"], a["entity_id"]))
                self.result["pending_approvals"].append(dict(a, rule_id="A001", overdue=a["due_date"] < self.config["as_of_date"],
                    overdue_days=max(0, (self.as_of - date.fromisoformat(a["due_date"])).days), action="跟进审批；通过后由责任人同步业务状态"))
        needed = [("BOM", b["bom_id"], b["owner"] if "owner" in b else "工艺主管") for b in self.boms.values() if b["status"] == "DRAFT"]
        needed += [("MATERIAL", m["material_id"], "质量主管") for m in self.mats.values() if m["status"] == "PENDING"]
        needed += [("PO", p["po_line_id"], "采购经理") for p in self.data["purchase_orders"] if p["status"] == "PENDING_APPROVAL"]
        for kind, ident, owner in needed:
            if (kind, ident) not in pending_keys:
                self.result["pending_approvals"].append(dict(approval_id=f"MISSING:{kind}:{ident}", rule_id="A002",
                    entity_type=kind, entity_id=ident, status="MISSING", owner=owner, due_date=None,
                    reason="业务对象需要审批，但没有待审批台账", overdue=False, overdue_days=0, action="补提审批"))

    def prepare_supply(self):
        self.free, self.own, self.po_left = {}, {}, {}
        self.protected_lots = defaultdict(Decimal)
        totals = defaultdict(Decimal)
        for a in self.data["allocations"]:
            if a["status"] == "ACTIVE":
                totals[a["lot_id"]] += dec(a["quantity"])
                self.own[a["allocation_id"]] = dec(a["quantity"])
        safety = {code: dec(m["safety_stock_qty"]) for code, m in self.mats.items()}
        for lot in sorted(self.lots.values(), key=lambda r: (r["received_date"], r["lot_id"])):
            lid, code = lot["lot_id"], lot["material_id"]
            reason = "数据或版本无效" if lid in self.bad_lots else "库存质检或冻结" if lot["status"] != "AVAILABLE" else "库存入库日在快照日之后" if lot["received_date"] > self.config["as_of_date"] else None
            if reason:
                self.free[lid] = Decimal(0)
                self.exclude("INVENTORY", lid, code, dec(lot["quantity"]), reason)
                continue
            free = dec(lot["quantity"]) - totals[lid]
            protect = min(free, safety[code])
            safety[code] -= protect
            self.protected_lots[lid] = protect
            self.free[lid] = free - protect
            self.result["supply_snapshot"].append(dict(lot_id=lid, material_id=code, revision=lot["revision"],
                on_hand_qty=lot["quantity"], reserved_qty=number(totals[lid]), safety_protected_qty=number(protect), free_qty=number(self.free[lid]), uom=lot["uom"]))
        for p in self.data["purchase_orders"]:
            pid = p["po_line_id"]
            remaining = dec(p["ordered_qty"]) - dec(p["received_qty"]) - dec(p["cancelled_qty"])
            reason = "数据或版本无效" if pid in self.bad_pos else "采购未确认、已关闭或已取消" if p["status"] != "CONFIRMED" else "承诺到货日早于快照且未收，需重新确认" if p["expected_date"] < self.config["as_of_date"] else None
            self.po_left[pid] = max(Decimal(0), remaining) if not reason else Decimal(0)
            if reason:
                self.exclude("PO", pid, p["material_id"], remaining, reason)

    def consume(self, order, code, rev, need):
        total = {"reserved_qty": Decimal(0), "inventory_qty": Decimal(0), "po_qty": Decimal(0)}
        def take(source_type, source_id, amount, field, available_date=None):
            nonlocal need
            used = min(need, amount)
            if used > 0:
                total[field] += used
                need -= used
                self.result["supply_ledger"].append(dict(order_id=order["order_id"], material_id=code, revision=rev,
                    source_type=source_type, source_id=source_id, quantity=number(used), due_date=order["due_date"], available_date=available_date or self.config["as_of_date"]))
            return used
        eligible = [lot for lot in self.lots.values() if lot["material_id"] == code and lot["revision"] == rev
                    and lot["lot_id"] not in self.bad_lots and lot["status"] == "AVAILABLE" and lot["received_date"] <= self.config["as_of_date"]]
        eligible.sort(key=lambda r: (r["received_date"], r["lot_id"]))
        lot_ids = {lot["lot_id"] for lot in eligible}
        for a in self.data["allocations"]:
            if a["status"] == "ACTIVE" and a["order_id"] == order["order_id"] and a["lot_id"] in lot_ids:
                used = take("RESERVED", a["allocation_id"], self.own[a["allocation_id"]], "reserved_qty")
                self.own[a["allocation_id"]] -= used
        for lot in eligible:
            lid = lot["lot_id"]
            self.free[lid] -= take("INVENTORY", lid, self.free[lid], "inventory_qty")
        for p in sorted(self.data["purchase_orders"], key=lambda r: (r["expected_date"], r["po_line_id"])):
            if p["material_id"] == code and p["revision"] == rev and p["expected_date"] <= order["due_date"]:
                pid = p["po_line_id"]
                self.po_left[pid] -= take("PO", pid, self.po_left[pid], "po_qty", p["expected_date"])
        return need, total

    def plan_order(self, order, selected):
        def explode(code, rev, qty, path, depth):
            m = self.mats[code]
            gross = quantity(qty, m["uom"])
            net, consumed = self.consume(order, code, rev, gross)
            row = dict(order_id=order["order_id"], priority=order["priority"], due_date=order["due_date"],
                material_id=code, name=m["name"], revision=rev, uom=m["uom"], make_buy=m["make_buy"],
                level=depth, path=" / ".join(path + [f"{code}@{rev}"]), gross_qty=number(gross),
                **{key: number(value) for key, value in consumed.items()},
                net_qty=number(net), planned_make_qty=number(net) if m["make_buy"] == "MAKE" else 0,
                shortage_qty=number(net) if m["make_buy"] == "BUY" else 0)
            self.result["mrp_details"].append(row)
            if net and m["make_buy"] == "MAKE":
                for line in sorted(self.lines[selected[(code, rev)]], key=lambda l: (l["position"], l["line_id"])):
                    required = net * dec(line["qty_per"]) / (1 - dec(line["scrap_rate"]))
                    explode(line["component_id"], line["component_revision"], required, path + [f"{code}@{rev}"], depth+1)
        explode(order["material_id"], order["revision"], dec(order["quantity"]), [], 0)

    def aggregate_shortages(self):
        rows = {}
        for detail in self.result["mrp_details"]:
            if detail["make_buy"] != "BUY":
                continue
            key = (detail["order_id"], detail["material_id"], detail["revision"])
            if key not in rows:
                rows[key] = {k: detail[k] for k in ("order_id", "priority", "due_date", "material_id", "name", "revision", "uom")}
                rows[key].update({k: Decimal(0) for k in ("gross_qty", "reserved_qty", "inventory_qty", "po_qty", "shortage_qty")})
            for field in ("gross_qty", "reserved_qty", "inventory_qty", "po_qty", "shortage_qty"):
                rows[key][field] += dec(detail[field])
        for row in rows.values():
            if row["shortage_qty"] <= 0:
                continue
            for field in ("gross_qty", "reserved_qty", "inventory_qty", "po_qty", "shortage_qty"):
                row[field] = number(row[field])
            m = self.mats[row["material_id"]]
            row["suggested_order_date"] = (date.fromisoformat(row["due_date"]) - timedelta(days=m["lead_time_days"])).isoformat()
            row["expedite_required"] = row["suggested_order_date"] < self.config["as_of_date"]
            row["late_po_qty"] = number(sum((self.po_left[p["po_line_id"]] for p in self.data["purchase_orders"]
                if p["material_id"] == row["material_id"] and p["revision"] == row["revision"]
                and p["expected_date"] > row["due_date"]), Decimal(0)))
            row.update(rule_id="N001", severity="WARNING", late_po_note="运行结束后的未分配晚到量；跨工单仅作参考，不可相加",
                       action="加急采购或重排工单" if row["expedite_required"] else "按建议日期下单")
            self.result["net_shortages"].append(row)
        self.result["net_shortages"].sort(key=lambda r: (r["priority"], r["due_date"], r["material_id"]))

    def run(self):
        valid = self.validate_schema()
        if valid:
            self.structural_checks()
            self.approval_checks()
            self.prepare_supply()
            for order in sorted(self.data["production_orders"], key=lambda r: (r["priority"], r["due_date"], r["order_id"])):
                state = dict(order_id=order["order_id"], material_id=order["material_id"], quantity=order["quantity"], due_date=order["due_date"])
                if order["status"] != "RELEASED":
                    state.update(status="SKIPPED", reason="工单未发布或已取消")
                else:
                    selected, reasons = self.validate_order(order)
                    if getattr(self, "invalid_driver", False):
                        reasons.append("主数据安全库存驱动无效")
                    if reasons:
                        state.update(status="BLOCKED", reason="；".join(reasons))
                    else:
                        self.plan_order(order, selected)
                        state.update(status="PLANNED", reason="已完成有限供应净需求计算")
                self.result["order_status"].append(state)
            self.aggregate_shortages()
        else:
            self.result["order_status"] = [dict(order_id=r.get("order_id", "UNKNOWN"), status="BLOCKED", reason="输入模式错误，全部MRP已暂停")
                for r in self.data.get("production_orders", []) if isinstance(r, dict)] if isinstance(self.data.get("production_orders"), list) else []
        blocked = sum(r["status"] == "BLOCKED" for r in self.result["order_status"])
        canonical = json.dumps(dict(data=self.data, config=self.config, rules=self.rules), sort_keys=True, ensure_ascii=False).encode()
        self.result["metadata"] = dict(company=self.config["company"], as_of_date=self.config["as_of_date"],
            generated_at=datetime.now(timezone.utc).isoformat(), rule_version=self.config["rule_version"],
            input_sha256=hashlib.sha256(canonical).hexdigest(), data_mode="SIMULATED",
            planning_status="INPUT_INVALID" if not valid else "PARTIAL" if blocked else "COMPLETE",
            planning_note="受阻工单未计入缺料，不能将已知缺料视为全部需求" if blocked or not valid else "全部已发布工单完成计算",
            assumptions=["全部数据为虚构，非生产工艺参数或真实供应承诺。", "需求日为齐套日期；不倒推自制工序时间，不计算产能、MOQ、替代料或多工厂调拨。", "自制件先扣可用供应，再对净额逐层展开；损耗用量=净投产量×单耗/(1-损耗率)。", "EA按每条展开路径向上取整，M/G保留6位并向上取整。安全库存只保护快照可用现货，不增加补库需求。", "库存为快照日现存量，采购仅按未收未取消余额计算；已收部分应已包含于库存，且不会重复计入在途。", "外部工单预留以EXT-开头为模拟外部需求；所有ACTIVE预留都保护，未用的本单预留不自动释放。", "审批台账不自动改变业务状态；完成审批后需人工同步物料、BOM或采购状态并重跑。"])
        self.result["summary"] = dict(**{key: len(self.result[key]) for key in CATEGORIES},
            planned_orders=sum(r["status"] == "PLANNED" for r in self.result["order_status"]),
            blocked_orders=blocked, skipped_orders=sum(r["status"] == "SKIPPED" for r in self.result["order_status"]),
            shortage_materials=len({r["material_id"] for r in self.result["net_shortages"]}),
            overdue_approvals=sum(bool(r["overdue"]) for r in self.result["pending_approvals"]))
        return self.result


def run_checks(root):
    return Engine(*load_project(root)).run()
