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
