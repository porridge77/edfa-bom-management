"""Usage: python main.py check | serve | init-demo."""
import argparse
import json
from pathlib import Path
import sys

from bom_manager.demo import write_demo
from bom_manager.engine import Engine, load_project
from bom_manager.reports import write_reports
from bom_manager.server import serve

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="EDFA BOM 管理示例（全部模拟数据）")
    parser.add_argument("command", choices=["check", "serve", "init-demo"], nargs="?", default="check")
    parser.add_argument("--root", type=Path, default=ROOT, help="项目目录，默认脚本所在目录")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--force", action="store_true", help="显式允许覆盖模拟数据，仅用于init-demo")
    parser.add_argument("--fail-on-issues", action="store_true", help="CI模式：任何四类结果非空或工单受阻，返回2")
    args = parser.parse_args()
    try:
        if args.command == "init-demo":
            write_demo(args.root / "data", args.force)
            print("模拟数据已生成。运行 python main.py check 输出报告。")
        elif args.command == "serve":
            serve(args.root, args.port, not args.no_browser)
        else:
            data, config, rules = load_project(args.root)
            result = Engine(data, config, rules).run()
            out = write_reports(args.root, result, data, rules)
            print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
            print(f"计算状态：{result['metadata']['planning_status']}\n报告目录：{out}")
            if args.fail_on_issues and (any(result[key] for key in ("structure_errors", "version_conflicts", "net_shortages", "pending_approvals")) or result["summary"]["blocked_orders"] or result["metadata"]["planning_status"] == "INPUT_INVALID"):
                return 2
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(f"执行失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
