import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from inventory import Inventory
from feedback_model import Removal

class TestRemoval(unittest.TestCase):
    def setUp(self):
        self.model = Inventory()
        self.a = self.model.add("A", "Light", False)
        self.b = self.model.add("B", "Battery")
        self.removal = Removal(self.model)

    def test_remove(self):
        self.removal.remove(self.a.id)
        self.assertNotIn(self.a.id, self.model.devices)

    def test_undo_restores_identity_and_fields(self):
        self.removal.remove(self.a.id)
        self.assertTrue(self.removal.undo())
        self.assertEqual(self.model.devices[self.a.id], self.a)
        self.assertFalse(self.removal.undo())

    def test_empty_undo(self):
        self.assertFalse(self.removal.undo())

    def test_latest_only(self):
        self.removal.remove(self.a.id)
        self.removal.remove(self.b.id)
        self.removal.undo()
        self.assertNotIn(self.a.id, self.model.devices)
        self.assertIn(self.b.id, self.model.devices)

    def test_missing_id(self):
        with self.assertRaises(KeyError):
            self.removal.remove("missing")
        self.assertIsNone(self.removal.last)

    def test_collision_does_not_overwrite(self):
        self.removal.remove(self.a.id)
        self.model.devices[self.a.id] = self.a
        self.model.edit(self.a.id, "Changed", "Light", True)
        self.assertFalse(self.removal.undo())
        self.assertEqual(self.model.devices[self.a.id].name, "Changed")
