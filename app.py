"""Serves the page and its data on this computer only."""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8032
APP = Path(__file__).resolve().parent / 'app'


class Page(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split('?')[0]
        if path not in ('/', '/data.json'):
            return self.send_error(404)
        self.path = '/page.html' if path == '/' else path
        super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    ThreadingHTTPServer(('127.0.0.1', PORT), partial(Page, directory=APP)).serve_forever()
