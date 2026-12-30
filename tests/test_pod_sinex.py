"""Regression tests for POD SINEX selection. Run with unittest discover -s tests."""
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pod_app.pod_sinex import select_sinex


class TestPodSinex(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.start = datetime(2026, 12, 27)
        self.end = datetime(2026, 12, 29, 23)

    def write(self, name, begin, end, ref, site="AREG", axes="XYZ"):
        path = self.root / name
        path.parent.mkdir(exist_ok=True)
        lines = [f"%=SNX 2.02 IGN 26:363:41397 IGN {begin} {end} C 3 2 S E",
                 "+SOLUTION/ESTIMATE"]
        for i, axis in enumerate(axes, 1):
            lines.append(f" {i:5d} STA{axis}   {site}  A    9 {ref} m    2  1.00000000000000e+06 0.00000e+00")
        path.write_text("\n".join(lines + ["-SOLUTION/ESTIMATE", "%ENDSNX", ""]))
        return path

    def select(self, **kwargs):
        return select_sinex(self.root, self.start, self.end, sites=["areg"], **kwargs)

    def test_single_ac_and_nearest_coordinate_epoch(self):
        old = self.write("2026/igs26P2449.snx", "26:347:00000", "26:354:00000", "26:350:43200")
        self.write("2026/igs26P2448.snx", "26:340:00000", "26:347:00000", "26:343:43200")
        esa = self.write("ESA0OPSFIN_example.SNX", "26:361:00000", "26:364:00000", "26:362:00000")
        self.assertEqual(self.select(), [old])
        self.assertEqual(self.select(ac=""), [old])
        self.assertEqual(self.select(ac="EsA"), [esa])
        with self.assertRaisesRegex(ValueError, "GFZ"):
            self.select(ac="gfz")

    def test_full_coverage_beats_nearby_estimates(self):
        self.write("igs26P2450.snx", "26:354:00000", "26:361:00000", "26:360:86300")
        full = self.write("IGS0OPSSNX_20263610000_07D_07D_CRD.SNX",
                          "26:361:00000", "27:003:00000", "26:364:43200")
        self.assertEqual(self.select(), [full])

    def test_cross_year_and_week(self):
        first = self.write("2026/igs26P2451.snx", "26:361:00000", "27:003:00000", "26:364:43200")
        second = self.write("2027/igs27P2452.snx", "27:003:00000", "27:010:00000", "27:006:43200")
        self.end = datetime(2027, 1, 4)
        self.assertEqual(self.select(), [first, second])

    def test_reference_epoch_month_boundary_and_bad_candidates(self):
        self.start = datetime(2027, 3, 31, 12)
        self.end = datetime(2027, 4, 2)
        self.write("igs_old.snx", "27:059:00000", "27:066:00000", "27:059:43199")
        self.write("igs_no_z.SNX", "27:090:00000", "27:093:00000", "27:091:43200", axes="XY")
        self.write("igs_other.snx", "27:090:00000", "27:093:00000", "27:091:43200", site="WHU2")
        with self.assertRaisesRegex(ValueError, "one calendar month"):
            self.select()
        valid = self.write("igs_ok.snx", "27:059:00000", "27:066:00000", "27:059:43200")
        self.assertEqual(self.select(), [valid])

    def test_nearest_can_be_after_start(self):
        self.write("igs26P2449.snx", "26:347:00000", "26:354:00000", "26:350:43200")
        future = self.write("2027/igs27P2452.snx", "27:003:00000", "27:010:00000", "27:006:00000")
        self.assertEqual(self.select(), [future])


if __name__ == "__main__":
    unittest.main()
