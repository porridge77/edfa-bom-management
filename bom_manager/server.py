"""Loopback-only dashboard with a read-only source API and local recompute."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from urllib.parse import urlparse
import webbrowser

from .engine import Engine, load_project
from .reports import write_reports


def serve(root, port=8765, open_browser=True):
    root = Path(root).resolve()
    lock = threading.Lock()
    state = {}
    def refresh():
        data, config, rules = load_project(root)
        result = Engine(data, config, rules).run()
        write_reports(root, result, data, rules)
        state.update(report=result, data=data, rules=rules)
    refresh()

    class Handler(BaseHTTPRequestHandler):
        def send(self, value, status=200, kind="application/json; charset=utf-8"):
            payload = value if isinstance(value, bytes) else json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/api/state":
                with lock:
                    self.send(state)
                return
            routes = {"/": (root / "web/index.html", "text/html; charset=utf-8"),
                      "/THIRD_PARTY_LICENSES.txt": (root / "web/THIRD_PARTY_LICENSES.txt", "text/plain; charset=utf-8")}
            for report in ("report.json", "summary.md", "dashboard.html", "structure_errors.json", "version_conflicts.json", "net_shortages.json", "pending_approvals.json", "supply_ledger.json", "mrp_details.json", "THIRD_PARTY_LICENSES.txt"):
                kind = "text/html; charset=utf-8" if report.endswith("html") else "text/markdown; charset=utf-8" if report.endswith("md") else "text/plain; charset=utf-8" if report.endswith("txt") else "application/json; charset=utf-8"
                routes[f"/reports/{report}"] = (root / "reports" / report, kind)
            if path in routes:
                file, kind = routes[path]
                with lock:
                    self.send(file.read_bytes(), kind=kind)
            elif path == "/favicon.ico":
                self.send(b"", 204, "image/x-icon")
            else:
                self.send({"error": "未找到此资源"}, 404)

        def do_POST(self):
            # Prevent unrelated web origins from triggering a local recalculation.
            host = self.headers.get("Host", "")
            if host not in {f"127.0.0.1:{port}", f"localhost:{port}"} or self.headers.get("Origin") not in {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}:
                self.send({"error": "仅接受本地看板请求"}, 403)
                return
            if urlparse(self.path).path != "/api/run":
                self.send({"error": "未找到此操作"}, 404)
                return
            with lock:
                try:
                    refresh()
                    self.send(state)
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    self.send({"error": f"检查失败，已保留上次成功结果：{exc}"}, 422)

        def log_message(self, fmt, *args):
            print(f"[BOM] {fmt % args}")

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(f"EDFA BOM 管理看板：{url}\n按 Ctrl+C 停止。", flush=True)
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
