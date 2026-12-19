"""Free-port static file server for browser tests (#512).

Every Playwright test used to start `python3 -m http.server <fixed port>`; ports were shared
between files (8191 by six of them), so running files in parallel, or next to a leftover
server, could serve the wrong thing or fail to bind. `start_static_server` binds port 0 so the
OS hands out a free port, and returns an object with `.port`, `.url`, `.terminate()` and
`.wait()` (the last two mirror `subprocess.Popen`, so existing teardown code is unchanged).

Usage in a test file (module-scoped fixture):

    from tests.static_server import start_static_server

    PORT = None  # set by the `server` fixture

    @pytest.fixture(scope="module")
    def server():
        global PORT
        srv = start_static_server(ROOT / "docs")
        PORT = srv.port
        yield srv
        srv.terminate()
        srv.wait()

The `static_server` pytest fixture in conftest.py wraps the same helper for new tests.
"""
import functools
import http.server
import threading
from pathlib import Path


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002 - keep test output clean
        pass


class StaticServer:
    """A threaded static file server on an OS-chosen free port (127.0.0.1 only)."""

    def __init__(self, directory):
        handler = functools.partial(_QuietHandler, directory=str(directory))
        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self._httpd.daemon_threads = True
        self.port = self._httpd.server_address[1]
        self.url = f"http://localhost:{self.port}/"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def terminate(self):
        self._httpd.shutdown()
        self._httpd.server_close()

    def wait(self):
        self._thread.join(timeout=5)


def start_static_server(directory) -> StaticServer:
    """Serve `directory` (path or str) on a free port; stop it with `.terminate()`."""
    return StaticServer(Path(directory))


# DATA-LOCAL (2026-12-19): the app reads data/ from raw.githubusercontent.com. A browser test
# that doesn't stub a file then depends on the live repo: on 2026-12-18 the repo was private
# for a while, every data file 404'd, and the Themes tests failed on PRs that never touched
# them. route_data_locally(page) serves those URLs from this checkout's data/ instead.
# Register it FIRST (right after new_page): Playwright runs the last-registered match first,
# so a test's own specific stubs still win.
REPO_DATA = Path(__file__).resolve().parent.parent / "data"


def route_data_locally(page):
    def handle(route):
        url = route.request.url.split("?")[0]
        rel = url.split("/data/", 1)[1] if "/data/" in url else ""
        f = (REPO_DATA / rel).resolve()
        if rel and f.is_file() and REPO_DATA in f.parents:
            ctype = "application/json" if f.suffix == ".json" else "text/csv"
            route.fulfill(status=200, body=f.read_bytes(), content_type=ctype,
                          headers={"Access-Control-Allow-Origin": "*"})
        else:
            route.fulfill(status=404, body="not in checkout")
    page.route("**/raw.githubusercontent.com/**/data/**", handle)
