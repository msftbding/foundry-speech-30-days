"""Serve the gallery locally: python3 serve.py [port]

Only site/ and days/ are served, on 127.0.0.1, so .env and other repo files
are never exposed.
"""

import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
ALLOWED = ("/site/", "/days/")


class Handler(SimpleHTTPRequestHandler):
    def send_head(self):
        self.range = None
        path = urlsplit(self.path).path
        if path in ("", "/", "/site"):
            self.send_response(302)
            self.send_header("Location", "/site/")
            self.end_headers()
            return None
        parts = path.split("/")
        if not path.startswith(ALLOWED) or any(p.startswith(".") for p in parts if p):
            self.send_error(404)
            return None
        ranged = self.send_range(path)
        return ranged if ranged is not None else super().send_head()

    def send_range(self, path):
        """Answer single byte-range requests so videos can be seeked."""
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        file_path = Path(self.translate_path(path))
        if not match or not file_path.is_file():
            return None
        size = file_path.stat().st_size
        start_text, end_text = match.groups()
        if start_text:
            start, end = int(start_text), int(end_text) if end_text else size - 1
        elif end_text:
            start, end = max(0, size - int(end_text)), size - 1
        else:
            return None
        end = min(end, size - 1)
        if start > end:
            self.send_error(416)
            return None
        self.range = (start, end)
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(str(file_path)))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        handle = file_path.open("rb")
        handle.seek(start)
        return handle

    def copyfile(self, source, outputfile):
        span = getattr(self, "range", None)
        if span is None:
            return super().copyfile(source, outputfile)
        self.range = None
        remaining = span[1] - span[0] + 1
        while remaining > 0:
            chunk = source.read(min(64 * 1024, remaining))
            if not chunk:
                break
            outputfile.write(chunk)
            remaining -= len(chunk)

    def list_directory(self, path):
        self.send_error(404)
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5190
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(ROOT)))
    print(f"Gallery at http://localhost:{port}/site/")
    server.serve_forever()


if __name__ == "__main__":
    main()
