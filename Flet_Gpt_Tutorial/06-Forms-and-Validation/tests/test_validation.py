import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from validation import validate

class ValidationTests(unittest.TestCase):
    def check(self, **changes):
        data = dict(name=" Ada ", email=" ada@example.org ", credits="3", major="DS", confirmed=True)
        data.update(changes)
        return validate(**data)
    def test_valid(self):
        record, errors = self.check()
        self.assertEqual(errors, {})
        self.assertEqual((record.name, record.email, record.credits), ("Ada", "ada@example.org", 3))
    def test_required(self):
        record, errors = self.check(name="  ", major=None, confirmed=False)
        self.assertIsNone(record)
        self.assertEqual(set(errors), {"name", "major", "confirmed"})
    def test_bad_email(self):
        for value in ("", "a@b", "a b@c.org", "a@@b.org"):
            with self.subTest(value=value):
                self.assertIn("email", self.check(email=value)[1])
    def test_bad_credits(self):
        for value in ("", "3.5", "abc", "0", "19"):
            with self.subTest(value=value):
                self.assertIn("credits", self.check(credits=value)[1])
    def test_boundaries(self):
        for value in ("1", "18"):
            self.assertIsNotNone(self.check(credits=value, major="CS")[0])
    def test_cross_field(self):
        self.assertIn("credits", self.check(credits="2")[1])
        self.assertIsNotNone(self.check(credits="2", major="CS")[0])
    def test_unknown_major(self):
        self.assertIn("major", self.check(major="BOGUS")[1])

if __name__ == "__main__":
    unittest.main()
