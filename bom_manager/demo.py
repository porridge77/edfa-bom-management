"""Deterministic, entirely fictional EDFA manufacturing data."""
import json
from pathlib import Path


def build_demo():
    materials = []
    def material(code, name, category, uom="EA", make_buy="BUY", safety=0,
                 status="ACTIVE", revisions=None, lead=14):
        materials.append(dict(material_id=code, name=name, category=category, uom=uom,
                              make_buy=make_buy, status=status, released_revisions=revisions or ["A"],
                              safety_stock_qty=safety, lead_time_days=lead,
                              supplier="自制" if make_buy == "MAKE" else "模拟供应商-光电"))
    material("EDFA-20", "C波段20dBm单通道掺铒光纤放大器", "成品", make_buy="MAKE", revisions=["B"])
    material("EDFA-23", "C波段23dBm高功率掺铒光纤放大器", "成品", make_buy="MAKE", revisions=["A", "B"])
    material("OPT-20", "20dBm光路组件", "半成品", make_buy="MAKE")
    material("OPT-23", "23dBm光路组件", "半成品", make_buy="MAKE")
    material("CTRL", "泵浦控制板组件", "半成品", make_buy="MAKE")
    material("PUMP-300", "980nm 300mW泵浦激光器", "光学器件", safety=2, lead=35)
    material("PUMP-500", "980nm 500mW泵浦激光器", "光学器件", safety=1, lead=42)
    material("EDF", "掺铒光纤", "光纤", uom="M", safety=5)
    material("WDM", "980/1550nm波分复用器", "光学器件", safety=2)
    material("ISO", "1550nm光隔离器", "光学器件", safety=2)
    material("TAP", "99:1分光监测耦合器", "光学器件")
    material("PD", "InGaAs监测光电二极管", "电子器件")
    material("PCB", "控制板空板", "电子器件")
    material("MCU", "泵浦控制MCU", "电子器件", safety=2)
    material("DRIVER", "低噪声泵浦驱动芯片", "电子器件")
    material("PSU", "12V电源模块", "电源")
    material("CASE", "铝合金机壳", "结构件")
    material("PATCH", "LC/APC光纤跳线", "光纤")
    material("LABEL", "序列号铭牌", "辅料")
    material("GLUE", "光学封装胶", "辅料", uom="G")
    material("THERM", "温度传感器（待准入）", "电子器件", status="PENDING")
    boms = []
    def bom(code, parent, revision="A", status="RELEASED", end=None):
        boms.append(dict(bom_id=code, material_id=parent, revision=revision, status=status,
                         effective_from="2026-01-01", effective_to=end,
                         owner="工艺工程组", approval_id="APR-001" if status == "DRAFT" else None))
    bom("B20-B", "EDFA-20", "B")
    bom("B23-A", "EDFA-23")
    bom("BO20-A", "OPT-20")
    bom("BO23-A", "OPT-23")
    bom("BC-A", "CTRL")
    bom("B20-C-DRAFT", "EDFA-20", "C", "DRAFT")
    # Two released headers for one revision: deliberately ambiguous.
    bom("B23-B-01", "EDFA-23", "B")
    bom("B23-B-02", "EDFA-23", "B")
    lines = []
    def line(bom_id, seq, component, qty, revision="A", uom="EA", scrap=0):
        base_id = f"{bom_id}-{seq:03}"
        line_id = base_id if not any(r["line_id"] == base_id for r in lines) else base_id + "-DUP"
        lines.append(dict(line_id=line_id, bom_id=bom_id, position=seq,
                          component_id=component, component_revision=revision,
                          qty_per=qty, uom=uom, scrap_rate=scrap))
    for root, optic in [("B20-B", "OPT-20"), ("B23-A", "OPT-23")]:
        for i, component in enumerate([optic, "CTRL", "PSU", "CASE", "PATCH", "LABEL"], 1):
            line(root, i * 10, component, 2 if component == "PATCH" else 1)
    for root, pump, fiber in [("BO20-A", "PUMP-300", 6), ("BO23-A", "PUMP-500", 8)]:
        line(root, 10, pump, 1)
        line(root, 20, "EDF", fiber, uom="M", scrap=0.02)
        line(root, 30, "WDM", 1)
        line(root, 40, "ISO", 2)
        line(root, 50, "TAP", 2)
        line(root, 60, "GLUE", 1.5, uom="G", scrap=0.05)
    for i, component in enumerate(["PCB", "MCU", "DRIVER", "PD"], 1):
        line("BC-A", i * 10, component, 2 if component == "PD" else 1)
    # Draft change deliberately contains independent structure/version defects.
    line("B20-C-DRAFT", 10, "EDFA-20", 1, revision="C")
    line("B20-C-DRAFT", 20, "UNKNOWN", 1)
    line("B20-C-DRAFT", 30, "PUMP-300", 1, revision="Z")
    line("B20-C-DRAFT", 30, "WDM", 0, uom="M")
    line("B20-C-DRAFT", 40, "THERM", 1)
    for b in ["B23-B-01", "B23-B-02"]:
        line(b, 10, "OPT-23", 1)
    # An orphan line cannot be used by any BOM.
    line("B-NOT-FOUND", 10, "ISO", 1)
    inventory = []
    def lot(code, qty, state="AVAILABLE", revision="A", suffix="01"):
        m = next(m for m in materials if m["material_id"] == code)
        inventory.append(dict(lot_id=f"LOT-{code}-{suffix}", material_id=code, revision=revision,
                              quantity=qty, uom=m["uom"], status=state,
                              warehouse="成品库" if m["category"] == "成品" else "原料及半成品库",
                              received_date="2026-12-01"))
    lot("EDFA-20", 3, revision="B")
    lot("OPT-20", 5)
    lot("CTRL", 8)
    for code, qty in {"PUMP-300":25,"PUMP-500":8,"EDF":260,"WDM":55,"ISO":110,
                      "TAP":120,"PD":100,"PCB":50,"MCU":38,"DRIVER":70,"PSU":60,
                      "CASE":80,"PATCH":160,"LABEL":100,"GLUE":200}.items():
        lot(code, qty)
    lot("PUMP-500", 10, "QUALITY_HOLD", suffix="Q")
    lot("MCU", 10, "AVAILABLE", revision="OLD", suffix="OLD")
    lot("WDM", 5, "BLOCKED", suffix="BLOCK")
    allocations = [
        dict(allocation_id="AL-001", lot_id="LOT-PUMP-300-01", order_id="EXT-001", quantity=5, status="ACTIVE"),
        dict(allocation_id="AL-002", lot_id="LOT-MCU-01", order_id="EXT-001", quantity=6, status="ACTIVE"),
        dict(allocation_id="AL-003", lot_id="LOT-ISO-01", order_id="WO-002", quantity=8, status="ACTIVE"),
        dict(allocation_id="AL-004", lot_id="LOT-PSU-01", order_id="EXT-001", quantity=4, status="ACTIVE"),
        dict(allocation_id="AL-005", lot_id="LOT-WDM-01", order_id="EXT-002", quantity=10, status="RELEASED"),
    ]
    orders = [
        dict(order_id="WO-001", material_id="EDFA-20", revision="B", quantity=40, due_date="2026-12-15", priority=1, status="RELEASED", customer="模拟通信客户甲"),
        dict(order_id="WO-002", material_id="EDFA-23", revision="A", quantity=25, due_date="2026-12-18", priority=2, status="RELEASED", customer="模拟通信客户乙"),
        dict(order_id="WO-003", material_id="EDFA-20", revision="C", quantity=10, due_date="2026-12-20", priority=3, status="RELEASED", customer="模拟研发试产"),
        dict(order_id="WO-004", material_id="EDFA-23", revision="B", quantity=8, due_date="2026-12-21", priority=4, status="RELEASED", customer="模拟升级订单"),
    ]
    pos = []
    def po(code, material_id, qty, received, eta, status="CONFIRMED", revision="A"):
        m = next(m for m in materials if m["material_id"] == material_id)
        pos.append(dict(po_line_id=code, material_id=material_id, revision=revision,
                        ordered_qty=qty, received_qty=received, cancelled_qty=0,
                        expected_date=eta, status=status, uom=m["uom"], supplier="模拟供应商-光电"))
    po("PO-001-10", "PUMP-300", 12, 2, "2026-12-12")
    po("PO-002-10", "PUMP-500", 20, 0, "2026-12-22")
    po("PO-003-10", "EDF", 180, 0, "2026-12-16")
    po("PO-004-10", "MCU", 20, 0, "2026-12-14")
    po("PO-005-10", "WDM", 15, 0, "2026-12-10", "PENDING_APPROVAL")
    po("PO-006-10", "ISO", 30, 0, "2026-12-11")
    po("PO-007-10", "PUMP-300", 6, 0, "2026-12-04")
    po("PO-008-10", "PCB", 20, 0, "2026-12-10", "CANCELLED")
    approvals = [
        dict(approval_id="APR-001", entity_type="BOM", entity_id="B20-C-DRAFT", status="PENDING", owner="工艺主管", submitted_date="2026-12-02", due_date="2026-12-05", reason="20dBm产品C版工程变更，需先修复结构与物料版本"),
        dict(approval_id="APR-002", entity_type="MATERIAL", entity_id="THERM", status="PENDING", owner="质量主管", submitted_date="2026-12-03", due_date="2026-12-09", reason="新增温度传感器供应商准入"),
        dict(approval_id="APR-003", entity_type="PO", entity_id="PO-005-10", status="PENDING", owner="采购经理", submitted_date="2026-12-04", due_date="2026-12-08", reason="WDM追加采购预算审批"),
        dict(approval_id="APR-004", entity_type="BOM", entity_id="B20-B", status="APPROVED", owner="工艺主管", submitted_date="2026-11-01", due_date="2026-11-05", reason="B版已完成审批"),
    ]
    return dict(materials=materials, boms=boms, bom_lines=lines, inventory=inventory,
                allocations=allocations, production_orders=orders, purchase_orders=pos, approvals=approvals)


def write_demo(directory: Path, force=False):
    directory.mkdir(parents=True, exist_ok=True)
    existing = [directory / f"{name}.json" for name in build_demo() if (directory / f"{name}.json").exists()]
    if existing and not force:
        raise FileExistsError("数据已存在；显式指定 --force 才会覆盖模拟数据。")
    for name, rows in build_demo().items():
        (directory / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
