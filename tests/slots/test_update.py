import os
import runpy
import stat
import struct
import subprocess
import tempfile
import unittest
import zlib
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

PROJECT = Path(__file__).resolve().parents[2]
STAGER = PROJECT / "scripts/slots/stage-slot"
STAGE = runpy.run_path(str(STAGER))
SLOT = runpy.run_path(str(PROJECT / "rootfs/overlay/usr/lib/alioth/alioth-mark-slot-successful"))
RELEASE = "7.4.0-alioth"
LEGACY_CMDLINE = "rdinit=/init alioth.rootdev=PARTLABEL=userdata alioth.rootsubvol=@"
CMDLINE = f"{LEGACY_CMDLINE}slot_a alioth.release={RELEASE}"


class StagingTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def boot_image(self, cmdline):
        image = self.base / "boot.img"
        data = bytearray(3 * 4096)
        struct.pack_into("<8s9I", data, 0, b"ANDROID!", 8, 0x80000, 12, 0x2000000, 0, 0, 256, 4096, 0)
        data[64 : 64 + len(cmdline)] = cmdline.encode()
        image.write_bytes(data)
        return image

    def test_bundle_for_inactive_slot_only(self):
        image = self.boot_image(CMDLINE)
        self.assertEqual(STAGE["image_release"](image, "a"), RELEASE)
        with self.assertRaises(ValueError):
            STAGE["image_release"](image, "b")
        image.write_bytes(image.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            STAGE["image_release"](image, "a")

    def test_host_checks_both_boot_modes_without_device_access(self):
        for cmdline, options in ((LEGACY_CMDLINE, []), (CMDLINE, ["--slot", "a"])):
            with self.subTest(cmdline=cmdline):
                image = self.boot_image(cmdline)
                command = [STAGER, "check-image", image, cmdline, *options]
                subprocess.run(command, check=True)
                with self.assertRaisesRegex(ValueError, "differs from build input"):
                    STAGE["image_release"](image, "a" if options else None, cmdline + " quiet")

        with self.assertRaisesRegex(ValueError, "unexpected kernel release"):
            STAGE["image_release"](self.boot_image(f"{LEGACY_CMDLINE} alioth.release={RELEASE}"), None)

    def test_module_tree_rejects_links_to_files_and_directories(self):
        files = STAGE["module_files"]
        directory = self.base / "kernel"
        directory.mkdir()
        module = directory / "test.ko"
        module.touch()
        self.assertEqual(files(self.base), ["kernel/test.ko"])
        for target in (directory, module):
            with self.subTest(target=target):
                link = self.base / "link"
                link.symlink_to(target)
                with self.assertRaisesRegex(ValueError, "unexpected module"):
                    files(self.base)
                link.unlink()

    def make_modules(self, source):
        (source / "kernel").mkdir(parents=True)
        (source / "kernel").chmod(0o777)
        for name in ("kernel/example.ko", "modules.dep", "modules.dep.bin"):
            path = source / name
            path.write_bytes(b"fixture")
            path.chmod(0o666)

    def test_module_copy_normalizes_permissions_and_ownership(self):
        source = self.base / "source"
        dest = self.base / "installed"
        self.make_modules(source)
        subprocess.run([STAGER, "copy-modules", source, dest], check=True, umask=0)
        for path in (dest, *dest.rglob("*")):
            info = path.stat()
            self.assertEqual(stat.S_IMODE(info.st_mode), 0o755 if path.is_dir() else 0o644)
            self.assertEqual(info.st_uid, os.geteuid())
            if not os.geteuid():
                self.assertEqual(info.st_gid, 0)
        self.assertEqual((dest / "kernel/example.ko").read_bytes(), b"fixture")
        with self.assertRaises(FileExistsError):
            STAGE["copy_modules"](source, dest)

    def test_trial_adds_thp_policy_without_touching_local_overrides(self):
        install = STAGE["install_thp_policy"]
        policies = PROJECT / "rootfs/overlay/usr/lib/tmpfiles.d"
        name = "90-alioth-thp.conf"
        override = self.base / "etc/tmpfiles.d" / name
        override.parent.mkdir(parents=True)
        override.write_text("# local policy\n")
        target = self.base / "usr/lib/tmpfiles.d" / name
        with patch.dict(install.__globals__, BUNDLE=policies):
            install(self.base)
            self.assertEqual(target.read_bytes(), (policies / name).read_bytes())
            self.assertEqual(override.read_text(), "# local policy\n")
            target.write_text("# edited vendor policy\n")
            with self.assertRaisesRegex(ValueError, "modified THP policy"):
                install(self.base)
            self.assertEqual(target.read_text(), "# edited vendor policy\n")

    def test_trial_dropins_stop_install_before_migration(self):
        install = STAGE["install_trial_units"]
        units = PROJECT / "rootfs/overlay/usr/lib/systemd/system"
        legacy = self.base / "etc/systemd/system/alioth-trial.timer"
        legacy.parent.mkdir(parents=True)
        (units / legacy.name).copy(legacy)
        for directory in (
            "etc/systemd/system/alioth-trial.timer.d",
            "etc/systemd/system/alioth-trial.service.d",
            "usr/lib/systemd/system/alioth-.service.d",
        ):
            with self.subTest(directory=directory), patch.dict(install.__globals__, BUNDLE=units):
                dropin = self.base / directory / "override.conf"
                dropin.parent.mkdir(parents=True)
                dropin.write_text("[Unit]\nConditionPathExists=/skip-trial\n")
                with self.assertRaisesRegex(ValueError, "trial unit drop-in"):
                    install(self.base)
                self.assertTrue(legacy.is_file())
                self.assertTrue(dropin.is_file())
                self.assertFalse((self.base / "usr/lib/systemd/system" / legacy.name).exists())
                dropin.unlink()

    def test_trial_units_migrate_only_matching_copies(self):
        install = STAGE["install_trial_units"]
        units = PROJECT / "rootfs/overlay/usr/lib/systemd/system"
        legacy = self.base / "etc/systemd/system"
        legacy.mkdir(parents=True)
        timer = legacy / "alioth-trial.timer"
        service = legacy / "alioth-trial.service"
        (units / timer.name).copy(timer)
        service.write_text("custom override\n")
        with patch.dict(install.__globals__, BUNDLE=units):
            with self.assertRaisesRegex(ValueError, "local trial unit"):
                install(self.base)
            self.assertTrue(timer.exists())
            self.assertEqual(service.read_text(), "custom override\n")
            (units / service.name).copy(service)
            install(self.base)
        self.assertFalse(timer.exists())
        self.assertFalse(service.exists())
        enabled = legacy / "sysinit.target.wants" / timer.name
        self.assertTrue(enabled.is_symlink())
        installed = self.base / "usr/lib/systemd/system" / timer.name
        self.assertEqual(installed.read_bytes(), (units / timer.name).read_bytes())

    def test_snapshot_preserves_data_mounts(self):
        text = (PROJECT / "rootfs/overlay/etc/fstab").read_text()
        first = STAGE["change_root"](text, "@", "@slot_a")
        self.assertEqual(first, text.replace("subvol=@,", "subvol=@slot_a,"))
        second = STAGE["change_root"](first, "@slot_a", "@slot_b")
        self.assertEqual(second, text.replace("subvol=@,", "subvol=@slot_b,"))
        for invalid in (first, text + text, text.replace("subvol=@,", "subvol=@,subvolid=5,")):
            with self.assertRaises(ValueError):
                STAGE["change_root"](invalid, "@", "@slot_a")

    def test_refuse_active_target_before_mounting(self):
        check = STAGE["check_source"]
        with patch.dict(check.__globals__, output=lambda *_: "_a"):
            with self.assertRaisesRegex(ValueError, "inactive slot"):
                check("a", self.base)

    def test_writer_requires_bundled_source_check_even_with_yes(self):
        source = PROJECT / "rootfs/overlay/usr/lib/alioth/alioth-write-boot"
        writer = self.base / source.name
        writer.write_text(
            source.read_text()
            .replace("$EUID", "0")
            .replace("/run/alioth-gpt.lock", "gpt.lock")
            .replace("/dev/disk/by-partlabel/", "devices/")
        )
        marker = self.base / "alioth-mark-slot-successful"
        marker.write_text("""#!/bin/sh
[ "$1" = --check-source ] || exit 2
flock -n gpt.lock true && exit 3
echo _a
exit 42
""")
        marker.chmod(0o755)
        image = self.boot_image(CMDLINE)
        result = subprocess.run(
            ["bash", writer, image, "--slot", "_b", "--yes"], cwd=self.base, capture_output=True, check=False,
        )
        self.assertEqual(result.returncode, 42, result.stderr)

    def test_prepare_then_publish_from_legacy_root(self):
        self.boot_image(CMDLINE)
        modules = self.base / "modules"
        self.make_modules(modules / RELEASE)
        script = """
            project=$PWD
            source scripts/rootfs/stage-files.sh
            stage_update "$@"
        """
        subprocess.run(
            ["bash", "-euc", script, "bundle", self.base, modules, RELEASE],
            cwd=PROJECT, check=True,
        )
        bundle = runpy.run_path(str(self.base / "update/stage-slot"))
        stage = bundle["stage"]
        args = SimpleNamespace(slot="a", top=self.base, action="prepare", replace_inactive=False)
        candidate = self.base / "@slot_a.new"
        live = self.base / "@slot_a"
        calls = []

        def run(*command):
            if command[0] in {"install", "chown", "systemctl"}:
                STAGE["run"](*command)
                return
            calls.append(command)
            if command[:3] == ("btrfs", "subvolume", "snapshot"):
                (candidate / "etc").mkdir(parents=True)
                (candidate / "etc/fstab").write_text("LABEL=arch-alioth / btrfs subvol=@ 0 0\n")
                (candidate / "sbin").mkdir()
                (candidate / "sbin/init").touch()
            elif command[0] == bundle["WRITER"]:
                self.assertFalse(live.exists())
                self.assertEqual(command[2:], ("--slot", "_a", "--yes"))
                lib = candidate / "usr/lib"
                self.assertEqual((lib / "modules" / RELEASE / "kernel/example.ko").read_bytes(), b"fixture")
                policy = Path("usr/lib/tmpfiles.d/90-alioth-thp.conf")
                self.assertEqual((candidate / policy).read_bytes(), (PROJECT / "rootfs/overlay" / policy).read_bytes())
                self.assertTrue((lib / "systemd/system/alioth-trial.service").is_file())
                wants = candidate / "etc/systemd/system/sysinit.target.wants"
                self.assertTrue((wants / "alioth-trial.timer").is_symlink())
            elif command[0] != "sync":
                self.fail(f"unexpected command {command}")

        def modinfo(*command):
            self.assertEqual(command[:5], ("modinfo", "-b", candidate, "-k", RELEASE))
            return RELEASE

        with patch.dict(
            stage.__globals__,
            output=modinfo,
            check_source=lambda *_: "@",
            check_dtbo=lambda *_: None,
            check_snapshot=lambda *_: None,
            run=run,
        ):
            stage(args)
            self.assertEqual(len(calls), 1)
            self.assertTrue((candidate / "etc/alioth-trial").is_file())
            self.assertIn("subvol=@slot_a ", (candidate / "etc/fstab").read_text())
            args.action = "publish"
            stage(args)
            self.assertEqual(calls[-2][0], bundle["WRITER"])
            self.assertTrue(live.exists())
            self.assertFalse(candidate.exists())

    def test_writer_failure_does_not_publish(self):
        root = self.base / "@slot_a.new"
        (root / "etc").mkdir(parents=True)
        (root / "sbin").mkdir()
        (root / "sbin/init").touch()
        (root / "etc/alioth-trial").write_text(f"_a {RELEASE} 8\n")
        (root / "etc/fstab").write_text("LABEL=arch-alioth / btrfs subvol=@slot_a 0 0\n")
        stage = STAGE["stage"]
        args = SimpleNamespace(slot="a", top=self.base, action="publish")
        with (
            patch.dict(
                stage.__globals__,
                image_release=lambda *_: RELEASE,
                check_source=lambda *_: "@",
                check_dtbo=lambda *_: None,
                check_snapshot=lambda *_: None,
                install_trial=lambda *_: None,
            ),
            patch.object(subprocess, "run", side_effect=subprocess.CalledProcessError(1, "writer")) as writer,
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                stage(args)
            self.assertEqual(writer.call_args.args[0][0], STAGE["WRITER"])
        self.assertTrue(root.exists())
        self.assertFalse((self.base / "@slot_a").exists())

    def test_fastboot_requires_a_pending_slot_and_valid_fallback(self):
        fake = self.base / "fastboot"
        fake.write_text("""#!/bin/sh
set -eu
[ "$1" = -s ] && [ "$2" = test-device ] || exit 2
case "$3" in
    --set-active=a) touch selected; exit 0 ;;
    reboot) touch rebooted; exit 0 ;;
    getvar) ;;
    *) exit 2 ;;
esac
case "$4" in
    product) v=alioth ;;
    unlocked) v=yes ;;
    slot-count) v=2 ;;
    snapshot-update-status) v=none ;;
    current-slot) if [ -f selected ]; then v=a; else v=b; fi ;;
    slot-successful:b) v=$SOURCE_OK ;;
    slot-successful:a) v=$TARGET_OK ;;
    slot-unbootable:?) v=no ;;
    slot-retry-count:a) v=7 ;;
    *) exit 2 ;;
esac
echo "$4: $v" >&2
""")
        fake.chmod(0o755)
        for source, target, success in (("no", "no", False), ("yes", "yes", False), ("yes", "no", True)):
            (self.base / "selected").unlink(missing_ok=True)
            result = subprocess.run(
                [PROJECT / "scripts/slots/activate-slot", "test-device", "a", "--activate"],
                cwd=self.base,
                capture_output=True,
                check=False,
                env={"PATH": f"{self.base}:{os.environ['PATH']}", "SOURCE_OK": source, "TARGET_OK": target},
            )
            self.assertEqual(result.returncode == 0, success, result.stderr)
            self.assertEqual((self.base / "selected").exists(), source == "yes")
            self.assertEqual((self.base / "rebooted").exists(), success)


def disk_image(active=0x34000000000000, fallback=0x72000000000000):
    image = bytearray(12 * 4096)
    entries = bytearray(256)
    for offset, name, attr in ((0, "boot_a", active), (128, "boot_b", fallback)):
        entries[offset] = 1
        struct.pack_into("<Q", entries, offset + 48, attr)
        entries[offset + 56 : offset + 68] = name.encode("utf-16-le")
    for lba, other, table in ((1, 11, 2), (11, 1, 10)):
        header = bytearray(92)
        struct.pack_into("<8s4I4Q", header, 0, b"EFI PART", 65536, 92, 0, 0, lba, other, 3, 9)
        struct.pack_into("<QIII", header, 72, table, 2, 128, zlib.crc32(entries))
        struct.pack_into("<I", header, 16, zlib.crc32(header))
        image[lba * 4096 : lba * 4096 + 92] = header
        image[table * 4096 : table * 4096 + 256] = entries
    return image


class TrialTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.disk = self.base / "disk"
        self.disk.write_bytes(disk_image())
        self.trial = self.base / "trial"
        self.trial.write_text(f"_a {os.uname().release} 8\n")
        self.inspect = SLOT["inspect_or_mark"]
        cmdline = CMDLINE.replace(RELEASE, os.uname().release) + " androidboot.slot_suffix=_a"
        (self.base / "cmdline").write_text(cmdline)
        self.enterContext(
            patch.dict(
                self.inspect.__globals__,
                TRIAL=self.trial,
                EXPIRED=self.base / "expired",
                Path=lambda name: self.base / Path(name).name,
            )
        )
        self.mount = self.enterContext(patch.object(subprocess, "check_output", return_value="/@slot_a"))
        self.reboot = self.enterContext(patch.object(subprocess, "run"))

    def invoke(self, mode):
        with self.disk.open("r+b" if mode == "--mark-successful" else "rb", buffering=0) as stream:
            self.inspect(stream.fileno(), {"boot_a": 0, "boot_b": 1}, SLOT["parse_args"]([mode]))

    def test_timeout_never_writes_gpt_or_loops_on_stuck_counter(self):
        self.invoke("--expire-trial")
        self.reboot.assert_called_once_with(["systemctl", "--no-block", "reboot"], check=True)
        self.assertEqual(self.disk.read_bytes(), disk_image())
        with self.assertRaisesRegex(ValueError, "consume a retry"):
            self.invoke("--expire-trial")
        with self.assertRaisesRegex(ValueError, "expired"):
            self.invoke("--mark-successful")
        self.reboot.assert_called_once()

    def test_timeout_ignores_stale_files_and_syncs_before_reboot(self):
        stale = (self.trial.with_suffix(".new"), self.base / ".trial.interrupted")
        for path in stale:
            path.write_text("incomplete")
        synced = []

        def observe_sync(fd):
            self.reboot.assert_not_called()
            info = os.fstat(fd)
            count = self.trial.read_text().split()[-1]
            if stat.S_ISDIR(info.st_mode):
                self.assertTrue(os.path.samestat(info, self.base.stat()))
                synced.append(("directory", count))
            else:
                self.assertTrue(stat.S_ISREG(info.st_mode))
                synced.append(("file", count))

        with patch.object(os, "fsync", side_effect=observe_sync):
            self.invoke("--expire-trial")
        self.assertEqual(synced, [("file", "8"), ("directory", "6")])
        self.assertEqual(self.trial.read_text(), f"_a {os.uname().release} 6\n")
        self.reboot.assert_called_once()
        for path in stale:
            self.assertEqual(path.read_text(), "incomplete")

    def test_failed_trial_sync_never_requests_reboot(self):
        for failures, expected in (([OSError("file sync")], "8"), ([None, OSError("directory sync")], "6")):
            with self.subTest(expected=expected), patch.object(os, "fsync", side_effect=failures):
                self.trial.write_text(f"_a {os.uname().release} 8\n")
                with self.assertRaisesRegex(OSError, "sync"):
                    self.invoke("--expire-trial")
                self.assertEqual(self.trial.read_text(), f"_a {os.uname().release} {expected}\n")
                self.assertFalse(list(self.base.glob(".trial.*")))
                self.assertFalse((self.base / "expired").exists())
                self.reboot.assert_not_called()

    def test_confirm_disarms_timeout_and_preserves_fallback(self):
        self.invoke("--mark-successful")
        self.assertFalse(self.trial.exists())
        self.assertEqual(self.disk.read_bytes(), disk_image(active=0x7C000000000000))
        self.invoke("--expire-trial")
        self.reboot.assert_not_called()

    def test_subsequent_trial_requires_decreasing_count(self):
        self.invoke("--expire-trial")
        (self.base / "expired").unlink()
        self.disk.write_bytes(disk_image(active=0x2C000000000000))
        self.invoke("--expire-trial")
        self.assertEqual(self.reboot.call_count, 2)
        self.assertEqual(self.trial.read_text().split()[-1], "5")

    def test_no_reboot_without_fallback_or_matching_root(self):
        self.disk.write_bytes(disk_image(fallback=0xF2000000000000))
        with self.assertRaisesRegex(ValueError, "fallback"):
            self.invoke("--expire-trial")
        self.mount.return_value = "/@slot_b"
        with self.assertRaisesRegex(ValueError, "running slot"):
            self.invoke("--mark-successful")
        self.reboot.assert_not_called()

    def test_source_requires_both_success_and_no_trial(self):
        self.disk.write_bytes(disk_image(active=0x7C000000000000))
        with self.assertRaisesRegex(ValueError, "confirm"):
            self.invoke("--check-source")
        self.trial.unlink()
        with redirect_stdout(StringIO()) as output:
            self.invoke("--check-source")
        self.assertEqual(output.getvalue(), "_a\n")
        self.disk.write_bytes(disk_image())
        with self.assertRaisesRegex(ValueError, "confirm"):
            self.invoke("--check-source")

    def test_refuse_partial_gpt(self):
        disk = disk_image()
        disk[10 * 4096 :] = disk_image(fallback=0x71000000000000)[10 * 4096 :]
        self.disk.write_bytes(disk)
        for mode in ("--mark-successful", "--expire-trial", "--print-active", "--check-source"):
            with self.assertRaisesRegex(ValueError, "differ"):
                self.invoke(mode)
        self.assertEqual(self.disk.read_bytes(), disk)
        self.reboot.assert_not_called()
