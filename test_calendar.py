from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from urllib.parse import urlencode

from calendar_site import calendars


class CalendarContract(TestCase):
    def test_commit_survives_lost_acknowledgement(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'shows.db'
            with calendars(path, lose_first=True) as port:
                self.assertIn('waiting', self.post(port)[1])
            with calendars(path, lose_first=True) as port:
                self.assertEqual(self.post(port), (200, '<output>City-PS-014</output>'))
                self.assertEqual(self.post(port, 'Another title')[0], 409)
                self.assertEqual(self.post(port, '')[0], 400)
                self.assertEqual(self.post(port)[0], 200)

    @staticmethod
    def post(port, title='Paper Sky'):
        conn = HTTPConnection('127.0.0.1', port, timeout=3)
        try:
            conn.request('POST', '/City', urlencode(dict(
                code='PS-014', title=title, start='2027-01-08T20:00')))
            response = conn.getresponse()
            return response.status, response.read().decode()
        finally:
            conn.close()
