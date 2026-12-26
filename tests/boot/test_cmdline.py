import subprocess
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


def validate(cmdline: str, slot: str = "") -> subprocess.CompletedProcess[str]:
    script = """
        project=$PWD
        source scripts/lib/config.sh
        source scripts/boot/cmdline.sh
        source alioth.conf
        BOOT_CMDLINE=$1
        boot_cmdline "$2" 7.4.0-alioth
    """
    return subprocess.run(
        ["bash", "-eu", "-c", script, "boot-args", cmdline, slot],
        cwd=PROJECT,
        check=False,
        capture_output=True,
        text=True,
    )


class BootArgumentsTest(unittest.TestCase):
    def test_slot_selection(self) -> None:
        base = "rdinit=/init console=ttynull alioth.rootdev=PARTLABEL=userdata alioth.rootsubvol=@"
        for slot in "ab":
            result = validate(base, slot)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), f"{base}slot_{slot} alioth.release=7.4.0-alioth")
        self.assertNotEqual(validate(base, "c").returncode, 0)
        self.assertNotEqual(validate(base + " alioth.release=old", "a").returncode, 0)

    def test_cmdline_leaves_slot_detection_to_abl(self) -> None:
        original = "rdinit=/init console=ttynull alioth.root=PARTLABEL=userdata alioth.rootsubvol=@ loglevel=5"
        result = validate(original)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("root=", result.stderr)
        valid = original.replace("alioth.root=", "alioth.rootdev=")
        result = validate(valid)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), valid)

    def test_init_arguments_cannot_supply_the_kernel_console(self) -> None:
        result = validate(
            "rdinit=/init -- console=ttynull alioth.rootdev=PARTLABEL=userdata alioth.rootsubvol=@",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--", result.stderr)
