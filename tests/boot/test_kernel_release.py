import subprocess
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]


class KernelReleaseTest(unittest.TestCase):
    def test_release_matches_stable_tag_revision_and_profile(self):
        script = """
            project=$PWD
            source scripts/lib/config.sh
            source scripts/kernel/build-state.sh
            source scripts/kconfig/profile.sh
            source alioth.conf
            kbuild=$1
            KERNEL_TAG=$2
            KERNEL_PROFILE=$3
            KERNEL_REVISION=2
            select_kernel_profile
            read_kernel_release
        """
        with tempfile.TemporaryDirectory() as directory:
            release = Path(directory) / "include/config/kernel.release"
            release.parent.mkdir(parents=True)
            for tag, profile, value, valid in (
                ("v7.4", "production", "7.4.0-2-alioth", True),
                ("v7.4.1", "profiling", "7.4.1-2-profiling-alioth", True),
                ("v7.4", "production", "7.4.0-1-alioth", False),
                ("v7.4", "profiling", "7.4.0-2-alioth", False),
                ("v7.4.1", "production", "7.4.0-2-alioth", False),
            ):
                with self.subTest(tag=tag, profile=profile, value=value):
                    release.write_text(value + "\n")
                    result = subprocess.run(
                        ["bash", "-eu", "-c", script, "release", directory, tag, profile],
                        cwd=PROJECT, capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode == 0, valid, result.stderr)
                    if not valid:
                        self.assertIn("Expected kernel release", result.stderr)
