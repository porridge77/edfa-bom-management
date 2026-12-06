"""Portable reports; HTML works offline, JSON keeps every trace record."""
import json
from pathlib import Path
import shutil

LABELS = {"structure_errors": "结构错误", "version_conflicts": "版本冲突", "net_shortages": "净缺料", "pending_approvals": "待审批项"}


def write_reports(root, result, data, rules):
    root = Path(root)
    template_path = root / "web" / "index.html"
    if not template_path.is_file():
        raise ValueError("前端尚未构建，请先运行 build.bat（或 pnpm --dir frontend build）")
    template = template_path.read_text(encoding="utf-8")
    marker = '<script id="snapshot" type="application/json">null</script>'
    if marker not in template:
        raise ValueError("前端未构建或产物无效，请先运行 build.bat（或 pnpm --dir frontend build）")
    out = root / "reports"
    out.mkdir(parents=True, exist_ok=True)
    for name, value in [("report", result), *[(key, result[key]) for key in LABELS],
                        ("supply_ledger", result["supply_ledger"]), ("mrp_details", result["mrp_details"])]:
        target = out / f"{name}.json"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        tmp.replace(target)
    meta, summary = result["metadata"], result["summary"]
    text = ["# EDFA BOM 检查报告", "", f"企业：{meta['company']}（全部模拟）", "",
            f"快照：{meta['as_of_date']} | 规则：{meta['rule_version']} | 状态：{meta['planning_status']}", "",
            f"**{meta['planning_note']}**", "", "| 输出 | 记录数 |", "| --- | ---: |"]
    text.extend(f"| {label} | {summary[key]} |" for key, label in LABELS.items())
    text.extend(["", f"已计算工单：{summary['planned_orders']}；受阻工单：{summary['blocked_orders']}；已知缺料物料：{summary['shortage_materials']}。", "",
                 "不同物料和单位的缺料数量不相加。", "", "## 工单状态", "", "| 工单 | 状态 | 原因 |", "| --- | --- | --- |"])
    def clean(value):
        return str(value).replace("|", "／").replace("\n", " ")
    text.extend(f"| {clean(r['order_id'])} | {r['status']} | {clean(r['reason'])} |" for r in result["order_status"])
    for key in ("structure_errors", "version_conflicts"):
        text.extend(["", f"## {LABELS[key]}", "", "| 规则 | 对象 | 说明 |", "| --- | --- | --- |"])
        text.extend(f"| {r['rule_id']} | {clean(r['entity_id'])} | {clean(r['detail'])} |" for r in result[key])
    text.extend(["", "## 已知净缺料", "", "| 工单 | 物料 | 单位 | 毛需求 | 本单预留 | 共享现货 | 按期在途 | 净缺料 |", "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |"])
    text.extend("| " + " | ".join(clean(r[k]) for k in ("order_id", "material_id", "uom", "gross_qty", "reserved_qty", "inventory_qty", "po_qty", "shortage_qty")) + " |" for r in result["net_shortages"])
    text.extend(["", "## 待审批项", "", "| 单号 | 对象 | 责任人 | 截止 | 逾期 |", "| --- | --- | --- | --- | --- |"])
    text.extend(f"| {clean(r['approval_id'])} | {clean(r['entity_id'])} | {clean(r['owner'])} | {r.get('due_date') or '待补提'} | {'是' if r['overdue'] else '否'} |" for r in result["pending_approvals"])
    text.extend(["", "## 计算口径", "", *[f"- {a}" for a in meta["assumptions"]], "", f"输入 SHA-256：`{meta['input_sha256']}`", ""])
    (out / "summary.md").write_text("\n".join(text), encoding="utf-8")
    payload = json.dumps(dict(report=result, data=data, rules=rules), ensure_ascii=False, allow_nan=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = template.replace(marker, f'<script id="snapshot" type="application/json">{payload}</script>', 1)
    (out / "dashboard.html").write_text(html, encoding="utf-8")
    licenses = root / "web" / "THIRD_PARTY_LICENSES.txt"
    if licenses.is_file():
        shutil.copyfile(licenses, out / "THIRD_PARTY_LICENSES.txt")
    return out
