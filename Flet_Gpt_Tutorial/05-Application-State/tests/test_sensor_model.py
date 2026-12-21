import unittest
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from sensor_model import DashboardState, defaults, SENSORS

class TestDashboard(unittest.TestCase):
    def test_isolation(self):
        a, b = DashboardState(), DashboardState()
        a.sample("Temperature", random.Random(1))
        self.assertEqual(b.readings, defaults())
        self.assertEqual(b.activity, [])
        self.assertEqual(b.samples, 0)

    def test_refresh_and_reset(self):
        s = DashboardState()
        s.refresh()
        self.assertEqual(s.samples, 4)
        for name, _, _, low, high in SENSORS:
            self.assertTrue(low <= s.readings[name] <= high)
        s.reset()
        self.assertEqual(s.readings, defaults())
        self.assertEqual(s.samples, 0)
        self.assertEqual(len(s.activity), 1)

    def test_derived_and_log_limit(self):
        s = DashboardState()
        s.readings["Battery"] = 69
        self.assertTrue(s.low_battery)
        s.readings["Battery"] = 70
        self.assertFalse(s.low_battery)
        for _ in range(12):
            s.sample("Light")
        self.assertEqual(len(s.activity), 8)
        self.assertEqual(s.samples, 12)

    def test_unknown_sensor(self):
        s = DashboardState()
        with self.assertRaises(KeyError):
            s.sample("Unknown")
        self.assertEqual(s.samples, 0)

if __name__ == "__main__":
    unittest.main()
