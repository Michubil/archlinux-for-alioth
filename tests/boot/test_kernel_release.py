import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
check_revision = runpy.run_path(str(PROJECT / "scripts/ci/check-revision"))["check_revision"]


class RevisionTest(unittest.TestCase):
    def test_reuse_depends_on_stable_tag_and_changed_inputs(self):
        base = "KERNEL_TAG=v7.4\nKERNEL_REVISION=2\n"
        changed = "kernel/arch/arm64/configs/alioth.config"
        with self.assertRaisesRegex(ValueError, "increase KERNEL_REVISION"):
            check_revision(base, base, changed)
        with self.assertRaisesRegex(ValueError, "decreased"):
            check_revision(base, base.replace("=2", "=1"), "")
        check_revision(base, base, "")
        check_revision(base, base.replace("=2", "=3"), changed)
        check_revision(base, "KERNEL_TAG=v7.4.1\nKERNEL_REVISION=1\n", changed)
        check_revision("KERNEL_TAG=v7.4\n", base, changed)

    def test_missing_or_ambiguous_current_revision_fails(self):
        base = "KERNEL_TAG=v7.4\nKERNEL_REVISION=2\n"
        for revision in ("", "KERNEL_REVISION=0", "KERNEL_REVISION=3\nKERNEL_REVISION=2"):
            with self.subTest(revision=revision), self.assertRaisesRegex(ValueError, "KERNEL_REVISION"):
                check_revision(base, f"KERNEL_TAG=v7.4\n{revision}", "")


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
