"""Opens Import Gap in your browser. Needs only Python 3.9 or newer: nothing is installed or downloaded.

python start.py
"""
import sys, threading, urllib.request, webbrowser
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit('This needs Python 3.9 or newer: https://www.python.org/downloads')
sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import APP, PORT, Page  # noqa: E402
from functools import partial
from http.server import ThreadingHTTPServer

URL = f'http://127.0.0.1:{PORT}'

if __name__ == '__main__':
    try:
        if b'Import Gap' in urllib.request.urlopen(URL, timeout=2).read():
            print(f'Already running: {URL}')
            webbrowser.open(URL)
            sys.exit()
    except OSError:
        pass
    try:
        server = ThreadingHTTPServer(('127.0.0.1', PORT), partial(Page, directory=APP))
    except OSError as e:
        sys.exit(f'Port {PORT} is in use by another program: {e}')
    print(f'Ready: {URL}  (press Ctrl+C here to stop)')
    if '--quiet' not in sys.argv:
        threading.Timer(.5, webbrowser.open, [URL]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
