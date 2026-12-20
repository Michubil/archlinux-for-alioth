import subprocess
import tempfile
import unittest
from pathlib import Path

HELPER = Path(__file__).resolve().parents[2] / "devices/alioth/tools/alioth-rtc"


class AliothRtcTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.sample = self.root / "sample"
        self.raw = self.root / "raw_seconds"
        self.sync = self.root / "synchronized"
        (self.root / "since_epoch").write_text("1800000000\n")
        # Never call either clock utility on the host.
        self.script = """
            date() {
                if [[ $1 == +%s ]]; then echo 1800000000; else echo "date $*"; fi
            }
            hwclock() { echo "hwclock $*"; }
        """ + (HELPER.read_text().replace("/var/lib/alioth-rtc/sample", "./sample")
               .replace("/sys/class/rtc/rtc0", ".")
               .replace("/run/systemd/timesync/synchronized", "./synchronized"))

    def invoke(self, mode: str) -> str:
        return subprocess.check_output(
            ["bash", "-c", self.script, "alioth-rtc", mode], cwd=self.root, text=True,
        )

    def test_save_and_restore_raw_counter(self) -> None:
        self.raw.write_text("10000000\n")
        self.assertEqual(self.invoke("save"), "")
        self.assertFalse(self.sample.exists())
        self.sync.touch()
        command = "hwclock --rtc=/dev/rtc0 --systohc --utc --noadjfile\n"
        self.assertEqual(self.invoke("save"), command)
        self.assertEqual(self.sample.read_text(), "10000000 1800000000\n")
        self.sync.unlink()
        self.raw.write_text("10000060\n")
        self.assertEqual(self.invoke("restore"), "date -u --set=@1800000060\n" + command)
        self.raw.write_text("10\n")
        self.assertEqual(self.invoke("restore"), "")

    def test_no_rtc_write_on_older_kernels(self) -> None:
        self.sync.touch()
        self.assertEqual(self.invoke("save"), "")
        self.assertEqual(self.sample.read_text(), "1800000000 1800000000\n")
        self.assertEqual(self.invoke("restore"), "")
