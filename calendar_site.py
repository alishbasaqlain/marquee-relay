"""Two local calendar forms. Only loopback traffic, with disposable demo data."""
import sqlite3
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from urllib.parse import parse_qs

from ledger import CALENDARS, Show


@contextmanager
def calendars(path, lose_first=False):
    with sqlite3.connect(path) as db:
        db.execute('''CREATE TABLE IF NOT EXISTS listings(
            board TEXT, code TEXT, title TEXT, start TEXT, PRIMARY KEY(board, code))''')
    db.close()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, body, status=200):
            raw = body.encode()
            self.send_response(status)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            board = self.path[1:]
            if board not in CALENDARS:
                return self.send('Unknown calendar', 404)
            self.send(f"""<!doctype html><title>{board} calendar</title>
                <h1>{board} calendar</h1><form method="post">
                <label>Reference <input required name="code"></label>
                <label>Title <input required name="title"></label>
                <label>Doors <input required type="datetime-local" name="start"></label>
                <button>List performance</button></form>""")

        def do_POST(self):
            nonlocal lose_first
            board = self.path[1:]
            if board not in CALENDARS:
                return self.send('Unknown calendar', 404)
            try:
                size = int(self.headers.get('Content-Length', '0'))
                if not 0 < size <= 4096:
                    raise ValueError
                values = parse_qs(self.rfile.read(size).decode(), strict_parsing=True)
                show = Show(**{k: v[0] for k, v in values.items() if len(v) == 1})
            except (ValueError, TypeError):
                return self.send('Invalid listing', 400)
            key = (board, show.code)
            db = sqlite3.connect(path)
            try:
                with db:
                    query = db.execute('INSERT OR IGNORE INTO listings VALUES(?,?,?,?)',
                                       (*key, show.title, show.start))
                    row = db.execute('SELECT title,start FROM listings WHERE board=? AND code=?',
                                     key).fetchone()
                    created = query.rowcount == 1
            finally:
                db.close()
            if row != (show.title, show.start):
                return self.send('<p id="conflict">Check original listing</p>', 409)
            if lose_first and created:
                lose_first = False
                return self.send('<p>Still waiting for confirmation</p>')
            self.send(f'<output>{board}-{show.code}</output>')

    with HTTPServer(('127.0.0.1', 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join()
