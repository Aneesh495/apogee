"""Regression tests for the standalone SVG visualizer."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import xml.etree.ElementTree as ET

from apogee_viz import render_svg_gantt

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

    def test_nonpositive_schedule_height_cannot_overwrite_existing_svg(self):
        with TemporaryDirectory() as directory:
            target = Path(directory) / "schedule.svg"
            target.write_text("previous svg", encoding="utf-8")
            for height in (0, -10):
                with self.subTest(height=height):
                    with self.assertRaisesRegex(ValueError, "height must be positive"):
                        render_svg_gantt([], target, height=height)
                    self.assertEqual(target.read_text(encoding="utf-8"), "previous svg")

    def test_each_contact_row_fits_the_svg_viewport(self):
        contacts = [{"from_to": f"Link {i}", "start_s": i, "end_s": i + 10}
                    for i in range(14)]
        with TemporaryDirectory() as directory:
            output = Path(directory) / "schedule.svg"
            render_svg_gantt(contacts, str(output))
            chart = ET.parse(output).getroot()
            ns = {"svg": "http://www.w3.org/2000/svg"}
            height = float(chart.attrib["viewBox"].split()[-1])
            bars = chart.findall("svg:rect", ns)
            self.assertEqual(len(bars), len(contacts))
            self.assertEqual(float(chart.attrib["height"]), height)
            self.assertGreaterEqual(height, max(
                float(bar.attrib["y"]) + float(bar.attrib["height"]) for bar in bars
            ))

    def test_contact_chart_fits_a_narrow_custom_width(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "schedule.svg"
            contacts = [{"from_to": "Link", "start_s": 0, "end_s": 100},
                        {"from_to": "Link", "start_s": 99.9, "end_s": 100}]
            render_svg_gantt(contacts, str(output), width=480)
            chart = ET.parse(output).getroot()
            ns = {"svg": "http://www.w3.org/2000/svg"}
            width = float(chart.attrib["viewBox"].split()[2])
            self.assertEqual(width, 480)
            axis_end = float(chart.find("svg:line", ns).attrib["x2"])
            self.assertLess(axis_end, width)
            for bar in chart.findall("svg:rect", ns):
                self.assertLessEqual(float(bar.attrib["x"]) + float(bar.attrib["width"]),
                                     axis_end + 0.1)

    def test_invalid_contact_intervals_cannot_replace_a_chart(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "schedule.svg"
            output.write_text("previous chart")
            for start,end in ((-1,10),(10,5),(1,1),(float("nan"),4),
                              (0,float("inf")),(True,2)):
                with self.subTest(start=start,end=end):
                    with self.assertRaisesRegex(ValueError,"contact interval"):
                        render_svg_gantt([{"from_to":"Synthetic","start_s":start,"end_s":end}],output)
                    self.assertEqual(output.read_text(),"previous chart")

    def test_contact_chart_preserves_ampersands_in_station_names(self):
        label = "SAT-01 to Research & Tracking"
        with TemporaryDirectory() as directory:
            output = Path(directory) / "schedule.svg"
            render_svg_gantt([{"from_to": label, "start_s": 10, "end_s": 20}], str(output))
            chart = ET.parse(output).getroot()
            labels = [node.text for node in chart.findall("{http://www.w3.org/2000/svg}text")]
            self.assertIn(label, labels)

    def test_demo_cannot_overwrite_the_constellation_with_the_schedule(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "cgr_schedule.svg"
            output.write_text("existing result", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--demo", "--out", str(output)],
                cwd=directory, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("different output paths", result.stderr)
            self.assertEqual(output.read_text(encoding="utf-8"), "existing result")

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
