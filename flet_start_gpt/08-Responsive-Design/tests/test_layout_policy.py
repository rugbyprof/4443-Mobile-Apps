import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from layout_policy import columns, orientation
from sensor_model import DashboardState

class LayoutTests(unittest.TestCase):
    def test_boundaries(self):
        for width, expected in [(320,1),(599,1),(600,2),(1199,2),(1200,4),(1600,4)]:
            with self.subTest(width=width):
                self.assertEqual(columns(width), expected)
    def test_orientation(self):
        self.assertEqual(orientation(390,844), "portrait")
        self.assertEqual(orientation(844,390), "landscape")
        self.assertEqual(orientation(500,500), "square")
    def test_layout_does_not_mutate_state(self):
        state = DashboardState()
        state.sample("Battery")
        before = (state.readings.copy(), state.samples, state.activity.copy())
        for width in (320, 800, 1400, 320):
            columns(width)
        self.assertEqual(before, (state.readings, state.samples, state.activity))
