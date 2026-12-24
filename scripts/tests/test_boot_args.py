import subprocess
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


def validate(profile: str, cmdline: str, slot: str = "") -> subprocess.CompletedProcess[str]:
    script = """
        device_dir=devices/alioth
        source scripts/lib/image-inputs
        source scripts/lib/boot-args
        source "$device_dir/boot.conf"
        BOOT_CMDLINE=$2
        BOOT_PRODUCTION_CMDLINE=$2
        boot_cmdline "$1" "$3" 7.4.0-alioth-production
    """
    return subprocess.run(
        ["bash", "-eu", "-c", script, "boot-args", profile, cmdline, slot],
        cwd=PROJECT,
        check=False,
        capture_output=True,
        text=True,
    )


class BootArgumentsTest(unittest.TestCase):
    def test_slot_is_selected_only_for_production(self) -> None:
        base = "rdinit=/init console=ttynull alioth.rootdev=PARTLABEL=userdata alioth.rootsubvol=@"
        for slot in "ab":
            result = validate("production", base, slot)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), f"{base}slot_{slot} alioth.release=7.4.0-alioth-production")
        self.assertNotEqual(validate("production", base, "c").returncode, 0)
        self.assertNotEqual(validate("production", base + " alioth.release=old", "a").returncode, 0)
        self.assertNotEqual(
            validate(
                "bringup", "rdinit=/sbin/bringup-init console=tty0 console=ttyGS0 reboot=warm", "a"
            ).returncode,
            0,
        )

    def test_ram_requires_warm_reset(self) -> None:
        # The original RAM boot used the cold reset default and lost pstore.
        original = "rdinit=/sbin/bringup-init console=tty0 console=ttyGS0 loglevel=7"
        for reboot in ("", " reboot=cold", " reboot=warm reboot=cold"):
            with self.subTest(reboot=reboot):
                result = validate("bringup", original + reboot)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("reboot=warm", result.stderr)
        valid = original + " reboot=warm"
        result = validate("bringup", valid)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), valid)

    def test_production_leaves_slot_detection_to_abl(self) -> None:
        original = "rdinit=/init console=ttynull alioth.root=PARTLABEL=userdata alioth.rootsubvol=@ loglevel=5"
        result = validate("production", original)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("root=", result.stderr)
        valid = original.replace("alioth.root=", "alioth.rootdev=")
        result = validate("production", valid)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), valid)

    def test_init_arguments_cannot_supply_the_kernel_console(self) -> None:
        result = validate(
            "production",
            "rdinit=/init -- console=ttynull alioth.rootdev=PARTLABEL=userdata alioth.rootsubvol=@",
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--", result.stderr)
