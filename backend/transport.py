"""Reuse the Academy HTTP routes without opening a network socket."""
import io
from backend.app import AcademyHandler


class InProcessHandler(AcademyHandler):
    def __init__(self, database_path, path: str, method: str = "GET", body: bytes = b""):
        self.database_path = database_path
        self.server = object()
        self.path = path
        self.headers = {"Content-Length": str(len(body))}
        self.rfile = io.BytesIO(body)
        self.wfile = io.BytesIO()
        self.response_headers = {}
        self.status = 200
        if method not in {"GET", "HEAD", "POST", "DELETE"}:
            self.send_json({"error": "Method not allowed."}, 405)
        else:
            getattr(self, "do_" + method)()

    def send_response(self, status, message=None):
        self.status = int(status)

    def send_header(self, name, value):
        self.response_headers[name] = str(value)

    def end_headers(self):
        pass

    def send_error(self, code, message=None, explain=None):
        self.send_json({"error": message or "Not found."}, code)
