import subprocess
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
BOARD = PROJECT / "devices/alioth"


class RootfsTest(unittest.TestCase):
    def setUp(self) -> None:
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.server = (PROJECT / "rootfs").copy(base / "rootfs") / "server"
        (base / "devices").mkdir()
        self.board = BOARD.copy(base / "devices/alioth")
        self.root = base / "target"
        self.reference = base / "sources/reference"
        self.sqe = self.reference / "linux-firmware/qcom/a650_sqe.fw"
        self.sqe.parent.mkdir(parents=True)
        # First eight bytes of the upstream SQE file, enough to read the version.
        self.sqe.write_bytes(bytes.fromhex("00000000 12d16d01"))
        self.accelerators = self.board / "firmware/k11a-acceleration.files"
        self.accelerators.write_text("linux-firmware/qcom/a650_sqe.fw qcom/a650_sqe.fw\n", encoding="utf-8")
        (self.reference / "regulatory.db").touch()
        (self.reference / "regulatory.db.p7s").touch()
        wlan = self.reference / "firmware/stock/modem-reference/image/qca6390"
        wlan.mkdir(parents=True)
        for name in ("amss20.bin", "m3.bin", "bd_k11a.elf"):
            (wlan / name).touch()

    def stage(self, *, boot: bool = False) -> subprocess.CompletedProcess[str]:
        script = """
            project=$PWD
            device_dir=$1
            export REGDB_DIR=$3
            source scripts/lib/image-inputs
            source scripts/lib/rootfs
            source "$device_dir/boot.conf"
            load_rootfs_config
        """
        if boot:
            script += 'install_wlan_firmware "$2/lib/firmware"'
        else:
            script += 'stage_rootfs_files "$2" production'
        return subprocess.run(
            ["bash", "-euo", "pipefail", "-c", script, "stage", self.board, self.root, self.reference],
            cwd=PROJECT,
            check=False,
            capture_output=True,
            text=True,
        )

    def test_current_board_inputs(self) -> None:
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)
        installed = self.root / "usr/lib/firmware"
        self.assertEqual((installed / "qcom/a650_sqe.fw").read_bytes(), self.sqe.read_bytes())
        self.assertTrue((installed / "ath11k/QCA6390/hw2.0/board.bin").is_file())

    def test_overlay_cannot_publish_machine_identity(self) -> None:
        for overlay, name in (
            (self.server, "etc/ssh/ssh_host_ed25519_key"),
            (self.server, "root/.ssh/authorized_keys"),
            (self.board / "overlay", "var/lib/iwd/test.psk"),
            (self.board / "overlay", "etc/systemd/network/10-alioth-wlan.link"),
        ):
            with self.subTest(name=name):
                source = overlay / name
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text("fixture\n", encoding="utf-8")
                result = self.stage()
                source.unlink()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(name, result.stderr)
                self.assertFalse((self.root / name).exists())

    def test_overlay_cannot_replace_firmware(self) -> None:
        override = self.server / "usr/lib/firmware/qcom/a650_sqe.fw"
        override.parent.mkdir(parents=True)
        override.write_bytes(self.sqe.read_bytes())
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("firmware manifest", result.stderr)

    def test_duplicate_wlan_target_fails_before_copy(self) -> None:
        manifest = self.board / "firmware/qca6390-k11a.files"
        manifest.write_text("amss20.bin amss.bin\nm3.bin amss.bin\n", encoding="utf-8")
        for boot, directory in ((True, "lib"), (False, "usr/lib")):
            with self.subTest(boot=boot):
                result = self.stage(boot=boot)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("duplicate firmware destination", result.stderr)
                self.assertFalse((self.root / directory / "firmware/ath11k/QCA6390/hw2.0/amss.bin").exists())

    def test_wlan_board_data_must_not_be_shadowed(self) -> None:
        manifest = self.board / "firmware/qca6390-k11a.files"
        original = manifest.read_text(encoding="utf-8")
        manifest.write_text(original + "bd_k11a.elf board-2.bin\n", encoding="utf-8")
        result = self.stage(boot=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("board-2.bin", result.stderr)

    def test_rootfs_detects_board_data_from_base_system(self) -> None:
        generic = self.root / "usr/lib/firmware/ath11k/QCA6390/hw2.0/board-2.bin"
        generic.parent.mkdir(parents=True)
        generic.touch()
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("board-2.bin", result.stderr)

    def test_nas_mount_must_allow_offline_boot(self) -> None:
        fstab = self.board / "overlay/etc/fstab"
        original = fstab.read_text(encoding="utf-8")
        mount = "nas:/data /mnt/data nfs4"
        fstab.write_text(f"{original}{mount} defaults 0 0\n", encoding="utf-8")
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("noauto", result.stderr)
        fstab.write_text(f"{original}{mount} noauto 0 0\n", encoding="utf-8")
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_networkd_matches_station_driver_and_usb_identity(self) -> None:
        wlan = self.board / "overlay/etc/systemd/network/20-wlan.network"
        wlan_original = wlan.read_text(encoding="utf-8")
        for setting in ("Driver=ath11k_pci", "WLANInterfaceType=station"):
            with self.subTest(file="20-wlan.network", setting=setting):
                wlan.write_text(wlan_original.replace(setting, ""), encoding="utf-8")
                result = self.stage()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(setting, result.stderr)
        wlan.write_text(wlan_original, encoding="utf-8")

        usb = self.board / "overlay/etc/systemd/network/30-usb-debug.network"
        usb_original = usb.read_text(encoding="utf-8")
        for setting in ("Driver=g_ether", "MACAddress=02:4b:34:30:00:02"):
            with self.subTest(file="30-usb-debug.network", setting=setting):
                usb.write_text(usb_original.replace(setting, ""), encoding="utf-8")
                result = self.stage()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(setting, result.stderr)
        usb.write_text(
            usb_original.replace("MACAddress=02:4b:34:30:00:02", "MACAddress=02:4B:34:30:00:02"),
            encoding="utf-8",
        )
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_usb_debug_can_start_without_carrier(self) -> None:
        network = self.board / "overlay/etc/systemd/network/30-usb-debug.network"
        original = network.read_text(encoding="utf-8")
        for setting in ("RequiredForOnline=no", "ConfigureWithoutCarrier=yes"):
            with self.subTest(setting=setting):
                network.write_text(original.replace(setting, ""), encoding="utf-8")
                result = self.stage()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(setting, result.stderr)

    def test_iwd_must_keep_the_factory_interface(self) -> None:
        config = self.board / "overlay/etc/iwd/main.conf"
        old_config = config.read_text(encoding="utf-8").replace("DefaultInterface=ath11k_pci\n", "")
        config.write_text(old_config, encoding="utf-8")
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("DefaultInterface=ath11k_pci", result.stderr)

    def test_wlan_batches_dma_only_for_the_known_pcie_group(self) -> None:
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)
        helper = self.root / "usr/lib/alioth/alioth-wlan-rx"
        wlan = self.root / "sys/class/net/wlan0"
        (wlan / "queues/rx-0").mkdir(parents=True)
        (wlan / "queues/rx-0/rps_cpus").write_text("0\n")
        driver = self.root / "sys/bus/pci/drivers/ath11k_pci"
        driver.mkdir(parents=True)
        group = self.root / "sys/kernel/iommu_groups/6"
        members = group / "devices"
        port = members / "0000:00:00.0"
        radio = members / "0000:01:00.0"
        for dev, product in ((port, "0x010b"), (radio, "0x1101")):
            dev.mkdir(parents=True)
            (dev / "vendor").write_text("0x17cb\n")
            (dev / "device").write_text(product + "\n")
        (wlan / "device").symlink_to(radio)
        (radio / "driver").symlink_to(driver)
        (radio / "iommu_group").symlink_to(group)
        mode = group / "type"

        def apply(initial: str) -> str:
            mode.write_text(initial + "\n")
            subprocess.run([helper, self.root], check=True)
            return mode.read_text().strip()

        self.assertEqual(apply("DMA"), "DMA-FQ")
        self.assertEqual(apply("identity"), "identity")
        (members / "0000:01:00.1").mkdir()
        self.assertEqual(apply("DMA"), "DMA")
        (members / "0000:01:00.1").rmdir()
        (radio / "device").write_text("0x1103\n")
        self.assertEqual(apply("DMA"), "DMA")

    def test_wlan_receive_steering(self) -> None:
        result = self.stage()
        self.assertEqual(result.returncode, 0, result.stderr)
        wlan = self.root / "sys/class/net/wlan0"
        driver = self.root / "sys/bus/pci/drivers/ath11k_pci"
        driver.mkdir(parents=True)
        msi = wlan / "device/msi_irqs"
        msi.mkdir(parents=True)
        (wlan / "device/driver").symlink_to(driver)

        def irq(number: int, action: str, vector: int, *, member: bool = True) -> Path:
            if member:
                (msi / str(number)).touch()
            actions = self.root / f"sys/kernel/irq/{number}/actions"
            actions.parent.mkdir(parents=True)
            actions.write_text(action + "\n")
            actions.with_name("hwirq").write_text(f"{vector}\n")
            affinity = self.root / f"proc/irq/{number}/smp_affinity_list"
            affinity.parent.mkdir(parents=True)
            affinity.write_text("0\n")
            return affinity

        # QCA6390 leaves vector 17 unused. The busiest groups are 14, 21 and 22.
        data = {v: irq(185 + v, "DP_EXT_IRQ", v) for v in (14, 15, 16, 18, 19, 20, 21, 22, 23, 24)}
        other = [irq(188, "ce0", 3), irq(202, "mhi,DP_EXT_IRQ", 17), irq(220, "DP_EXT_IRQ", 14, member=False)]
        queues = [wlan / f"queues/rx-{n}/rps_cpus" for n in range(2)]
        for mask in queues:
            mask.parent.mkdir(parents=True)
            mask.write_text("0\n")

        helper = self.root / "usr/lib/alioth/alioth-wlan-rx"
        self.assertTrue(helper.is_file(), "missing WLAN receive steering in the production rootfs")
        rule = self.root / "etc/udev/rules.d/80-alioth-wlan.rules"
        service = self.root / "etc/systemd/system/alioth-wlan-rx.service"
        self.assertIn(f'ENV{{SYSTEMD_WANTS}}+="{service.name}"', rule.read_text())
        self.assertIn(f"ExecStart=/{helper.relative_to(self.root)}", service.read_text().splitlines())
        subprocess.run([helper, self.root], check=True)
        self.assertEqual([data[v].read_text().strip() for v in (14, 21, 22)], ["4", "5", "6"])
        self.assertEqual([data[v].read_text().strip() for v in (14, 15, 16, 20)], ["4", "5", "6", "4"])
        self.assertEqual([p.read_text().strip() for p in other], ["0", "0", "0"])
        self.assertEqual([int(p.read_text(), 16) for p in queues], [0x70, 0x70])

    def test_reject_stock_sqe(self) -> None:
        self.sqe.write_bytes(bytes.fromhex("00000000 93d06d01"))
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("0x093", result.stderr)
        self.assertIn("0x095", result.stderr)
        self.assertFalse((self.root / "usr/lib/firmware/qcom/a650_sqe.fw").exists())

    def test_require_installed_sqe(self) -> None:
        self.accelerators.write_text("linux-firmware/qcom/a650_sqe.fw qcom/wrong.fw\n", encoding="utf-8")
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("a650_sqe.fw", result.stderr)
        self.assertFalse((self.root / "usr/lib/firmware/qcom/wrong.fw").exists())

    def test_firstboot_cannot_confirm_the_slot(self) -> None:
        caller = self.board / "tools/alioth-firstboot"
        caller.write_text(
            'MARK_SLOT=/usr/lib/alioth/alioth-mark-slot-successful\n'
            'if [[ -x $MARK_SLOT ]]; then\n    "$MARK_SLOT"\nfi\n',
            encoding="utf-8",
        )
        result = self.stage()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(caller.name, result.stderr)
        self.assertIn("slot confirmation is manual", result.stderr)

    def test_service_requires_a_complete_read_only_slot_mode(self) -> None:
        unit = self.board / "overlay/etc/systemd/system/alioth-mark-slot.service"
        command = "[Service]\nType=oneshot\nExecStart=/usr/lib/alioth/alioth-mark-slot-successful"
        for args in ("", " --mark-successful", " --status-old", " --dry-run=yes"):
            with self.subTest(args=args):
                unit.write_text(f"{command}{args}\n", encoding="utf-8")
                result = self.stage()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(unit.name, result.stderr)
                self.assertIn("slot confirmation is manual", result.stderr)
        for option in ("--status", "--dry-run", "--print-active"):
            with self.subTest(option=option):
                unit.write_text(f"{command} {option}\n", encoding="utf-8")
                result = self.stage()
                self.assertEqual(result.returncode, 0, result.stderr)
