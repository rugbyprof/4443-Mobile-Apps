import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from inventory import Inventory, seeded

class InventoryTests(unittest.TestCase):
    def test_search(self):
        self.assertEqual(len(seeded().select("  LAB ")), 2)
    def test_filter(self):
        self.assertEqual(len(seeded().select(status="offline")), 1)
    def test_sort(self):
        self.assertEqual([d.name for d in seeded().select()], ["Lab A", "Lab B", "Robot", "Window"])
    def test_identity(self):
        m = Inventory(); a = m.add("Same", "Light"); b = m.add("Same", "Light")
        m.edit(a.id, "Changed", "Battery", False)
        self.assertNotEqual(a.id, b.id)
        self.assertEqual(m.devices[a.id].name, "Changed")
        m.remove(b.id); self.assertEqual(len(m.devices), 1)
    def test_invalid(self):
        m = Inventory()
        with self.assertRaises(ValueError): m.add(" ", "Light")
        with self.assertRaises(ValueError): m.add("A", "Invalid")
        self.assertFalse(m.devices)
    def test_projection(self):
        m = seeded(); self.assertEqual(m.select("missing"), []); self.assertEqual(len(m.devices), 4)
    def test_isolation(self):
        a, b = seeded(), seeded(); a.remove(next(iter(a.devices))); self.assertEqual(len(b.devices), 4)

if __name__ == "__main__": unittest.main()
