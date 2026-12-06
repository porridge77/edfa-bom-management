import json
from pathlib import Path
import tempfile
import unittest

from bom_manager.demo import build_demo
from bom_manager.engine import Engine
from bom_manager.reports import write_reports

ROOT = Path(__file__).resolve().parents[1]
MARKER = '<script id="snapshot" type="application/json">null</script>'


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.data = build_demo()
        self.rules = json.loads((ROOT / "rules.json").read_text(encoding="utf-8"))
        config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
        self.result = Engine(self.data, config, self.rules).run()

    def test_vue_snapshot_injection_and_script_escape(self):
        with tempfile.TemporaryDirectory(prefix="bom-report-") as directory:
            root = Path(directory).resolve()
            (root / "web").mkdir()
            (root / "web/index.html").write_text(f"<html><head>{MARKER}</head><body><div id='app'></div></body></html>", encoding="utf-8")
            self.data["materials"][0]["name"] = "</script><img src=x onerror=alert(1)>"
            write_reports(root, self.result, self.data, self.rules)
            html = (root / "reports/dashboard.html").read_text(encoding="utf-8")
            self.assertNotIn(MARKER, html)
            self.assertNotIn("</script><img", html)
            payload = html.split('<script id="snapshot" type="application/json">')[1].split("</script>")[0]
            snapshot = json.loads(payload)
            self.assertEqual(snapshot["data"]["materials"][0]["name"], self.data["materials"][0]["name"])
            saved = json.loads((root / "reports/report.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["summary"], self.result["summary"])

    def test_missing_build_marker_is_reported(self):
        with tempfile.TemporaryDirectory(prefix="bom-report-") as directory:
            root = Path(directory).resolve()
            (root / "web").mkdir()
            (root / "web/index.html").write_text("<html>old frontend</html>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "前端未构建"):
                write_reports(root, self.result, self.data, self.rules)
