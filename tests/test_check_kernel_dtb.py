from contextlib import redirect_stderr
from io import StringIO
import json
from pathlib import Path
import runpy
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import libfdt


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check-kernel-dtb"
check = runpy.run_path(str(SCRIPT))["check"]
COMPATIBLE = ("test,board", "test,soc")
SCHEMA_ID = "http://devicetree.org/schemas/test-board.yaml"


class CheckKernelDtbTests(unittest.TestCase):
    def setUp(self):
        temp = Path(self.enterContext(TemporaryDirectory()))
        self.dtb = temp / "board.dtb"
        self.schema = temp / "schema.json"
        self.schema.write_text(json.dumps({SCHEMA_ID: {}}), encoding="utf-8")
        self.validator = self.enterContext(patch.object(subprocess, "run"))
        self.validator.return_value = subprocess.CompletedProcess([], 0, stdout="")

    def write_dtb(self, second_start=0x100002000, second_status="okay"):
        tree = libfdt.FdtSw()
        tree.finish_reservemap()
        with tree.add_node(""):
            tree.property("compatible", ("\0".join(COMPATIBLE) + "\0").encode())
            with tree.add_node("reserved-memory"):
                tree.property_u32("#address-cells", 2)
                tree.property_u32("#size-cells", 2)
                with tree.add_node("first@100001000"):
                    tree.property("reg", struct.pack(">QQ", 0x100001000, 0x1000))
                with tree.add_node(f"second@{second_start:x}"):
                    tree.property("reg", struct.pack(">QQ", second_start, 0x1000))
                    tree.property_string("status", second_status)
        self.dtb.write_bytes(tree.as_fdt().as_bytearray())

    def validate(self, compatible=COMPATIBLE):
        check(str(self.dtb), str(self.schema), list(compatible), [SCHEMA_ID])

    def test_accepts_adjacent_64_bit_reservations(self):
        self.write_dtb()
        self.validate()

    def test_distinguishes_reservations_with_equal_low_address_cells(self):
        self.write_dtb(second_start=0x200001000)
        self.validate()

    def test_rejects_overlapping_enabled_reservations(self):
        self.write_dtb(second_start=0x100001800)
        with self.assertRaisesRegex(ValueError, "overlapping reserved memory"):
            self.validate()

    def test_accepts_overlapping_disabled_reservation(self):
        self.write_dtb(second_start=0x100001800, second_status="disabled")
        self.validate()

    def test_rejects_wrong_board_compatible(self):
        self.write_dtb()
        with self.assertRaisesRegex(ValueError, "expected compatible"):
            self.validate(["test,different-board", "test,soc"])

    def test_rejects_missing_required_schema(self):
        self.schema.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing required schemas"):
            self.validate()
        self.validator.assert_not_called()

    def test_rejects_validator_diagnostics_with_zero_exit_status(self):
        self.validator.return_value = subprocess.CompletedProcess([], 0, stdout="schema diagnostic")
        stderr = StringIO()
        with redirect_stderr(stderr):
            with self.assertRaisesRegex(ValueError, "schema validation failed"):
                self.validate()
        self.assertIn("schema diagnostic", stderr.getvalue())

    def test_rejects_validator_failure_without_diagnostics(self):
        self.validator.return_value = subprocess.CompletedProcess([], 1, stdout="")
        with self.assertRaisesRegex(ValueError, "validator exit 1"):
            self.validate()


if __name__ == "__main__":
    unittest.main()
