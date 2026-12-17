"""The Living World page opens at start in place of Mantella's own."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the server folder, as the test runner starts elsewhere
from living_world.web import launch


class Opener:
    def __init__(self, works=True):
        self.links, self.works = [], works

    def __call__(self, link, new=0):
        self.links.append(link)
        return self.works


class OpenInsteadOfMantella(unittest.TestCase):
    def test_opens_living_world_and_stops_mantella_opening_its_page(self):
        config, opener = SimpleNamespace(auto_launch_ui=True, port=4999), Opener()
        self.assertTrue(launch.open_instead_of_mantella(config, opener))
        self.assertEqual(opener.links, ['http://localhost:4999/living-world/'])
        self.assertFalse(config.auto_launch_ui)

    def test_setting_off_opens_nothing(self):
        config, opener = SimpleNamespace(auto_launch_ui=False, port=4999), Opener()
        self.assertFalse(launch.open_instead_of_mantella(config, opener))
        self.assertEqual(opener.links, [])

    def test_other_port_is_used(self):
        config, opener = SimpleNamespace(auto_launch_ui=True, port=5123), Opener()
        launch.open_instead_of_mantella(config, opener)
        self.assertEqual(opener.links, ['http://localhost:5123/living-world/'])

    def test_browser_refusing_is_only_logged(self):
        config = SimpleNamespace(auto_launch_ui=True, port=4999)
        with self.assertLogs(launch.log, 'WARNING'):
            self.assertTrue(launch.open_instead_of_mantella(config, Opener(works=False)))


if __name__ == '__main__':
    unittest.main(argv=sys.argv[:1])  # the test runner passes the server folder, which is not a test name
