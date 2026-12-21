"""The journal is independent of the destination. A lost receipt is recoverable."""
import json
import re
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime

CALENDARS = ('City', 'Campus')


@dataclass(frozen=True)
class Show:
    code: str
    title: str
    start: str

    def __post_init__(self):
        if not re.fullmatch(r'[A-Z]{2}-[0-9]{3}', self.code):
            raise ValueError('Use a stable show ID such as PS-014')
        if not self.title.strip() or len(self.title) > 96:
            raise ValueError('Title must be 1–96 characters')
        if datetime.strptime(self.start, '%Y-%m-%dT%H:%M').isoformat(timespec='minutes') != self.start:
            raise ValueError('Use venue local time YYYY-MM-DDTHH:MM')


class Journal:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS jobs(
                board TEXT, code TEXT, payload TEXT NOT NULL, receipt TEXT,
                PRIMARY KEY(board, code));
            CREATE TABLE IF NOT EXISTS history(
                seq INTEGER PRIMARY KEY, board TEXT, code TEXT, action TEXT,
                detail TEXT, logged TEXT DEFAULT CURRENT_TIMESTAMP);
        """)

    def record(self, board, show, action, detail):
        with self.db:
            self.db.execute('INSERT INTO history(board,code,action,detail) VALUES(?,?,?,?)',
                            (board, show.code, action, detail))

    def deliver(self, board, show, publish):
        """One worker. Repeating an ID with different content requires human review."""
        if board not in CALENDARS:
            raise ValueError('Unknown calendar')
        data = json.dumps(asdict(show), sort_keys=True)
        key = (board, show.code)
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO jobs VALUES(?,?,?,NULL)', (*key, data))
            saved, receipt = self.db.execute(
                'SELECT payload,receipt FROM jobs WHERE board=? AND code=?', key).fetchone()
        if data != saved:
            self.record(board, show, 'Review', 'Content changed under an existing ID')
            return None
        if receipt:
            self.record(board, show, 'Skipped', 'Already confirmed · ' + receipt)
            return receipt
        self.record(board, show, 'Attempt', 'Waiting for calendar receipt')
        try:
            receipt = publish(board, show)
        except TimeoutError:
            self.record(board, show, 'Uncertain', 'Confirmation timed out')
            return None
        if receipt != f'{board}-{show.code}':
            self.record(board, show, 'Review', 'Missing or mismatched receipt')
            return None
        with self.db:
            self.db.execute('UPDATE jobs SET receipt=? WHERE board=? AND code=?', (receipt, *key))
            self.record(board, show, 'Confirmed', receipt)
        return receipt
