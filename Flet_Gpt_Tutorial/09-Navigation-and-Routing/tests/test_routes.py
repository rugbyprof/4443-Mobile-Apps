import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from routes import resolve, stack_for, Route
from sensor_model import DashboardState

class RouteTests(unittest.TestCase):
    def test_tabs(self):
        for path, screen in [("/", "dashboard"), ("/activity", "activity"), ("/settings", "settings")]:
            self.assertEqual(resolve(path), Route(screen))
    def test_device(self):
        self.assertEqual(resolve("/device/light"), Route("device", "light"))
    def test_invalid(self):
        for path in ["/device/nope", "/device/light/extra", "/missing", "/device/"]:
            self.assertEqual(resolve(path).screen, "not_found")
    def test_stack(self):
        self.assertEqual(stack_for("/"), ["/"])
        self.assertEqual(stack_for("/device/light"), ["/", "/device/light"])
    def test_state_survives_route_resolution(self):
        state = DashboardState()
        state.sample("Light")
        value = state.readings["Light"]
        resolve("/activity")
        resolve("/device/light")
        self.assertEqual(state.samples, 1)
        self.assertEqual(state.readings["Light"], value)

if __name__ == "__main__":
    unittest.main()
