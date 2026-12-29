import subprocess
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


class KernelStateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.output = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def shell(self, code: str) -> subprocess.CompletedProcess[str]:
        script = """
            source scripts/lib/config.sh
            source scripts/kernel/build-state.sh
            output=$1
        """
        return subprocess.run(
            ["bash", "-euo", "pipefail", "-c", script + code, "build", self.output],
            cwd=PROJECT, capture_output=True, text=True, check=False,
        )

    def test_changed_inputs_abort_a_queued_build(self) -> None:
        result = self.shell("""
            revision=before
            kernel_inputs_hash() { echo "$revision"; }
            flock() { revision=after; }
            lock_kernel_output
        """)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("changed while waiting", result.stderr)

    def test_artifacts_include_modules_and_exclude_logs(self) -> None:
        for name in (
            "kbuild/arch/arm64/boot/Image", "kbuild/arch/arm64/boot/dts/board.dtb",
            "kbuild/.config", "kbuild/include/config/kernel.release",
            "kbuild/scripts/gen_init_cpio", "linux/scripts/gen_initramfs.sh",
            "modules/lib/modules/release/modules.dep", "modules/lib/modules/release/modules.dep.bin",
            "modules/lib/modules/release/kernel/example.ko",
        ):
            path = self.output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"fixture")
            if "/scripts/" in name:
                path.chmod(0o755)

        def artifacts() -> str:
            result = self.shell("KERNEL_DTB=board.dtb kernel_release=release kernel_artifacts_hash")
            self.assertEqual(result.returncode, 0, result.stderr)
            return result.stdout

        original = artifacts()
        staging = self.output / "staging"
        staging.mkdir()
        (self.output / "modules").rename(staging / "modules")
        result = self.shell('KERNEL_DTB=board.dtb kernel_release=release kernel_artifacts_hash "$output/staging"')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, original)
        (staging / "modules").rename(self.output / "modules")
        (self.output / "build.log").touch()
        self.assertEqual(artifacts(), original)
        image = self.output / "kbuild/arch/arm64/boot/Image"
        image.write_bytes(b"changed")
        self.assertNotEqual(artifacts(), original)
        image.write_bytes(b"fixture")
        (self.output / "modules/lib/modules/release/kernel/example.ko").unlink()
        self.assertNotEqual(artifacts(), original)
