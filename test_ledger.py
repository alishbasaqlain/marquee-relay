from unittest import TestCase
from unittest.mock import Mock
from ledger import Journal, Show


class Delivery(TestCase):
    def setUp(self):
        self.journal = Journal(':memory:')
        self.addCleanup(self.journal.db.close)
        self.show = Show('PS-014', 'Paper Sky', '2027-01-08T20:00')
        self.send = Mock(return_value='City-PS-014')

    def deliver(self):
        return self.journal.deliver('City', self.show, self.send)

    def test_duplicate(self):
        self.assertEqual(self.deliver(), self.deliver())
        self.send.assert_called_once()

    def test_changed_title(self):
        self.deliver()
        self.show = Show('PS-014', 'Replacement', self.show.start)
        self.assertIsNone(self.deliver())
        self.send.assert_called_once()

    def test_separate_boards(self):
        self.deliver()
        self.send.return_value = 'Campus-PS-014'
        self.assertEqual(self.journal.deliver('Campus', self.show, self.send), 'Campus-PS-014')

    def test_timeout(self):
        self.send.side_effect = [TimeoutError(), 'City-PS-014']
        self.assertIsNone(self.deliver())
        self.assertEqual(self.deliver(), 'City-PS-014')

    def test_bad_receipt(self):
        self.send.return_value = 'City-PS-015'
        self.assertIsNone(self.deliver())

    def test_invalid_destination(self):
        with self.assertRaises(ValueError):
            self.journal.deliver('Other', self.show, self.send)
        self.send.assert_not_called()

    def test_bad_input(self):
        for args in [('a', 'Show', self.show.start), ('XX-123', ' ', self.show.start),
                     ('XX-123', 'Show', '2027-02-29T10:00')]:
            with self.assertRaises(ValueError):
                Show(*args)
