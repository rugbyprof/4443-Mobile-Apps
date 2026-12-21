import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
from design_tokens import LIGHT, DARK, contrast, battery_status

class DesignTests(unittest.TestCase):
    def test_contrast(self):
        for p in (LIGHT, DARK):
            for bg in (p.surface, p.card):
                for fg in (p.text, p.muted, p.success, p.warning, p.error):
                    with self.subTest(fg=fg, bg=bg):
                        self.assertGreaterEqual(contrast(fg, bg), 4.5)
            self.assertGreaterEqual(contrast(p.primary, p.on_primary), 4.5)
    def test_black_white(self):
        self.assertAlmostEqual(contrast('#000000', '#FFFFFF'), 21)
    def test_status_boundaries(self):
        for value, role in [(64,'error'), (65,'warning'), (69,'warning'), (70,'success')]:
            self.assertEqual(battery_status(value)[1], role)

if __name__ == '__main__': unittest.main()
