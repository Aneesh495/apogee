"""Regression tests for the standalone SVG visualizer."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

SCRIPT = Path(__file__).with_name("apogee_viz.py").resolve()


class VisualizerTest(unittest.TestCase):
    def test_impossible_dimensions_do_not_write_svg(self):
        for sats, planes, message in ((5, 3, "divisible"), (4, 0, "positive"),
                                      (0, 3, "positive")):
            with self.subTest(sats=sats, planes=planes), TemporaryDirectory() as directory:
                output = Path(directory) / "orbits.svg"
                result = subprocess.run(
                    [sys.executable, str(SCRIPT), "--sats", str(sats), "--planes",
                     str(planes), "--out", str(output)],
                    cwd=directory, capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn(message, result.stderr)
                self.assertFalse(output.exists())

    def test_even_dimensions_write_parseable_svg(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "orbits.svg"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--sats", "6", "--planes", "3",
                 "--out", str(output)],
                cwd=directory, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Generated 6 satellites in 3 planes.", result.stdout)
            self.assertEqual(ET.parse(output).getroot().tag, "{http://www.w3.org/2000/svg}svg")


if __name__ == "__main__":
    unittest.main()
