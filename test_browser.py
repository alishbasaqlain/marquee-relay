import json
import tempfile
from pathlib import Path
from unittest import TestCase
from relay import run


class CalendarTest(TestCase):
    def test_lost_receipt_then_worker_restart(self):
        items = json.loads(Path(__file__).with_name('shows.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            first = run(items, folder, lose_first=True)
            self.assertEqual(len(first['listings']), 3)
            self.assertEqual(first['history'][1][2], 'Uncertain')
            change = dict(items[0], start='2027-01-08T20:30', boards=['City'])
            replay = run(items + [change], folder)
            self.assertEqual(replay['listings'], first['listings'])
            self.assertEqual([r[2] for r in replay['history'][6:]],
                             ['Attempt', 'Confirmed', 'Skipped', 'Skipped', 'Review'])

    def test_invalid_batch_has_no_side_effects(self):
        items = json.loads(Path(__file__).with_name('shows.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                run(items + [dict(items[0], boards=['West'])], Path(tmp))
            self.assertFalse(list(Path(tmp).iterdir()))
