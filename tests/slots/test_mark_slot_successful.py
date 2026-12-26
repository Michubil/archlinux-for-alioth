import runpy
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path

tool = Path(__file__).resolve().parents[2] / "rootfs/overlay/usr/lib/alioth/alioth-mark-slot-successful"
parse_args = runpy.run_path(str(tool))["parse_args"]


class SlotModeTest(unittest.TestCase):
    def test_reject_abbreviated_modes(self) -> None:
        for option in ("--m", "--mark", "--mark-successfu", "--stat", "--print", "--dry"):
            with self.subTest(option=option):
                with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
                    parse_args([option])
                self.assertEqual(error.exception.code, 2)

    def test_only_full_write_mode_requests_a_write(self) -> None:
        for option in ("--status", "--print-active", "--dry-run", "--mark-successful"):
            with self.subTest(option=option):
                self.assertEqual(parse_args([option]).mark_successful, option == "--mark-successful")
