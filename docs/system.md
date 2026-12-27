# Alioth boot image and Arch Linux ARM rootfs

The personal cloud server boots from local UFS and uses Wi-Fi for remote SSH access. USB-C normally supplies power. Fastboot recovery requires a USB data connection.

## Host build

Complete the [host setup](kernel-build.md#host-setup-and-build-options) and [boot image prerequisites](kernel-build.md#boot-image-prerequisites). Stage the [accelerator firmware](acceleration.md#firmware-staging) under `sources/reference/`, including the upstream `linux-firmware/` tree for Adreno SQE and GMU.

For a new installation, build the boot image and Btrfs image from the same kernel build. The [rootfs builder](../scripts/build-rootfs) needs root for loop mounts and file ownership. Package installation uses the host DNS settings and requires an enabled `qemu-aarch64` binfmt handler.

```bash
sudo pacman -S --needed btrfs-progs qemu-user-static qemu-user-static-binfmt curl openssh
./scripts/build-kernel
./scripts/build-boot-image
sudo ./scripts/build-rootfs \
    --ssh-key /path/to/authorized-key.pub \
    --wifi-psk /path/to/network.psk
```

Supply one SSH public key. Keep the private key and iwd profile outside the repository. The optional `--wifi-psk` argument installs the profile under its network-specific filename in `/var/lib/iwd/`.

## Artifacts

Under `out/<tag>/`, use `boot-image/boot.img` and `rootfs/archlinux-alioth-btrfs.img` for initial installation. Keep the root image at mode `0600` because it can contain Wi-Fi credentials. Regenerate both images if you [rebuild the kernel](kernel-build.md#build-artifacts) between packaging steps. For an installed system, follow [boot slot updates](#boot-slot-updates).

## Boot chain and image format

The [board configuration](../alioth.conf) defines the AOSP v0 header and payload offsets. The kernel payload contains `gzip(wrapper + Image)` followed by the raw DTB. The separate gzip `newc` initramfs starts 32 MiB from the base so the decompressed kernel fits. The [packer](../scripts/build-boot-image) checks the payload sizes and compares the unpacked contents.

The image uses a [wrapper](../scripts/boot/wrap-arm64-image) following the [arm64 boot protocol](https://docs.kernel.org/arch/arm64/booting.html) and the [arm64 maintainers' suggestion](https://www.spinics.net/lists/kernel/msg5873936.html). Its header advertises +512 KiB. A single unconditional branch skips 1.5 MiB to the unchanged Linux Image, preserving the live FDT pointer in x0. The effective size includes the prefix and BSS. Linux has 30 MiB before the ramdisk. This is a non-EFI path only.

Verify the decompressed payload and then check `/proc/iomem` as root on the handset. With the same ABL base, expect `Kernel code` at `0xa0200000` and no `Kernel image misaligned at boot` in the current kernel log. A matching Android header alone is not proof of placement.

ABL supplies the live FDT, RAM banks, reservations, ramdisk extent and final command line. The installed Alioth ABL blocks `fastboot boot` while the active slot retains its stock DTBO; mainline boots require an erased target DTBO partition. [Boot evidence](research/target-unit.md#boot-and-recovery)

## Boot display

The [initramfs](../initramfs/init) writes one black frame through simplefb before waiting for the root partition. The console stays on `ttynull`. The panel can remain powered while black. If the framebuffer is unavailable or the write fails, boot continues and the kernel log records `could not clear the bootloader splash`. See the [kernel configuration](../kernel/arch/arm64/configs/alioth.config).

## Offline clock recovery

The PM8150 RTC is a shared seconds counter, not a UTC clock. Like [postmarketOS on Alioth](https://github.com/nasaarmas/pmaports-alioth/blob/HEAD/device-xiaomi-alioth/APKBUILD), keep a per-device calibration on disk. Do not assume another SM8250 board's SDAM cell is available: [SteamOS for Alioth](https://github.com/xmkxabc/steamosforalioth/blob/HEAD/docs/alioth.md) reports a roughly 64-year error with that layout.

The [downstream RTC patch](../kernel/patches/0004-rtc-pm8xxx-keep-the-alioth-epoch-correction-in-memory.patch) exposes `rtc0/raw_seconds` only on Alioth without a hardware write or persistent offset backend. In that mode `RTC_SET_TIME` changes the driver's in-memory epoch offset, never the PMIC counter. The helper uses util-linux `hwclock --systohc --utc --noadjfile` only in this mode. Reads of `/dev/rtc0`, `since_epoch` and `timedatectl` should report UTC after calibration. The raw value can still correspond to 1970.

`alioth-rtc-save.path` watches the timesyncd synchronization marker. The save service also runs at multi-user startup to cover an earlier sync. It records the raw counter and UTC seconds together in `/var/lib/alioth-rtc/sample`. Before timesyncd starts on the next boot, `alioth-rtc-restore.service` advances the system clock by the elapsed counter time relative to that sample. It skips a missing sample, a backwards counter or a gap over 366 days. The first boot still needs NTP. Do not transfer the sample between phones.

## Storage migration and recovery

The image contains one Btrfs filesystem for the existing GPT partition `PARTLABEL=userdata`. It starts at byte zero of that partition. Keep the UFS partition table and its protective MBR in place.

The build uses 4096-byte Btrfs sectors and loop-device logical sectors. It selects `single` data, `dup` metadata, `no-holes`, `free-space-tree` and `block-group-tree`. The root mount uses `compress=zstd:1` and `noatime`. The kernel enables asynchronous discard when the device supports it. [Btrfs format options](https://btrfs.readthedocs.io/en/latest/mkfs.btrfs.html) · [Mount options](https://btrfs.readthedocs.io/en/latest/ch-mount-options.html)

The [Alioth UFS rule](../rootfs/overlay/usr/lib/udev/rules.d/80-alioth-ufs.rules) selects `DMA-FQ` on the dedicated UFS IOMMU group. Linux batches translation invalidations to reduce completion latency. DMA translation stays enabled, but the controller can retain access to unmapped pages until the next flush. Check `/sys/bus/platform/devices/1d84000.ufshc/iommu_group/type` after boot. To restore strict invalidation, remove the rule and reboot. Keep the root storage driver bound.

The separate devfreq entry sets a 300 MHz floor to keep [short synchronous reads](research/target-unit.md#ufs) in HS-G4. Check `/sys/class/devfreq/1d84000.ufshc/min_freq` for `300000000`. Clock gating and runtime suspend stay enabled. To restore automatic downscaling, remove just the devfreq entry and reboot.

**Writing the Btrfs image to the single shared `userdata` partition overwrites Android's F2FS filesystem and user data.** Selecting slot A changes the boot target and cannot restore the old filesystem. The [partition map](research/target-unit.md#device-and-storage) lists separate `boot_a` and `boot_b` partitions and one `userdata`.

Obtain explicit storage migration authorization before writing to `userdata`. See [device acceptance](testing.md#device-acceptance) for post-installation checks.

If the system fails to boot, connect a USB host, enter bootloader Fastboot manually (hold **Power** for over 10 seconds to restart an unresponsive handset, then hold **Volume Down + Power**) and check `fastboot devices` on that host. If `getvar:max-download-size` returns `GetVar Variable Not found`, an authorized `fastboot reboot bootloader` can restore the UEFI Fastboot session. After migration, treat Android startup on A as unverified.

The [initramfs](../initramfs/init) mounts the local Btrfs root independently of ABL’s appended `root=` argument. Use `alioth.rootdev=` to preserve the bootloader’s slot suffix. [B-slot confirmation record](research/target-unit.md#slot-confirmation)

The kernel uses `console=ttynull` to provide `/dev/console` on the headless kernel. On a root mount failure, PID 1 logs to `/dev/kmsg` and requests a reboot after 15 seconds. The `alioth.rescue=1` shell requires an interactive console. The initramfs has neither ACM nor SSH. Its USB management service starts only after the root handoff.

The kernel requests panic on oops and a 10-second panic timeout. The system configures `RuntimeWatchdogSec=30s`. Verify the watchdog reset, bootloader retry counter and actual fallback destination independently before relying on unattended recovery.

## First boot and services

System settings live in [rootfs/overlay](../rootfs/overlay/) with device [tools](../rootfs/overlay/usr/lib/alioth/). Check `zramctl`, `swapon --show`, `sysctl vm.swappiness vm.page-cluster` and `/sys/kernel/mm/transparent_hugepage/{enabled,defrag,shmem_enabled}` against the [swap](../rootfs/overlay/etc/systemd/zram-generator.conf), [VM settings](../rootfs/overlay/usr/lib/sysctl.d/90-zram.conf) and [THP policy](../rootfs/overlay/usr/lib/tmpfiles.d/90-alioth-thp.conf) after boot.

The kernel provides `pkcs8_key_parser` for Arch’s boot-time module list. Check `modinfo pkcs8_key_parser` and `sysctl kernel.sysrq` after boot. The default mask of 16 allows keyboard SysRq sync only, matching systemd. Serial SysRq is disabled. Privileged writes to `/proc/sysrq-trigger` bypass the mask.

| Component | Implemented behavior | Evidence to collect on Alioth |
| --- | --- | --- |
| Root filesystem | The [root mount](../rootfs/overlay/etc/fstab) uses `x-systemd.growfs` to grow Btrfs to the size of the existing partition at boot. | Check `systemd-growfs-root.service` and the filesystem size independently of Wi-Fi provisioning. |
| [Wi-Fi MAC](../rootfs/overlay/usr/lib/alioth/alioth-provision-wlan) | When `/etc/systemd/network/10-alioth-wlan.link` is missing or empty, read `/wlan_mac.bin` from `PARTLABEL=persist` using ext4 `ro,noload`. Publish the link file atomically. Apply and verify the address if `wlan0` already exists. | Check the file and live MAC. A failed read leaves provisioning pending. On subsequent boots udev applies the saved address when the interface appears. |
| Networking | The [iwd configuration](../rootfs/overlay/etc/iwd/main.conf) preserves the provisioned ath11k interface and disables Wi-Fi power saving. Networkd runs [DHCP on ath11k stations](../rootfs/overlay/etc/systemd/network/20-wlan.network). Resolved and timesyncd handle DNS and time sync. | Confirm `iwctl station wlan0 show` finds a station after boot. Verify 5 GHz association, reconnect, power-save state, DNS, time sync and remote SSH access. |

### USB networking included in the image

The current deployment uses no USB data link. The image still includes [Alioth NCM](../rootfs/overlay/usr/lib/systemd/system/alioth-usb-ncm.service). On UDC discovery, [usb-gadget.target](https://man7.org/linux/man-pages/man7/systemd.special.7.html) starts the service. Networkd matches [the gadget driver and device MAC](../rootfs/overlay/etc/systemd/network/30-usb-debug.network) and can assign `192.168.77.2/30` to `debug0` even without a connected host.

The [DWC3 rule](../rootfs/overlay/usr/lib/udev/rules.d/80-alioth-usb.rules) batches IOTLB invalidations for the USB controller to reduce NCM interrupt processing. Check that `/sys/bus/platform/devices/a600000.usb/iommu_group/` contains only `a600000.usb` under `devices/` and reports `DMA-FQ` in `type`. The controller can retain DMA access to unmapped pages until the next flush. Remove the USB rule and reboot to restore strict invalidation.

After binding the gadget, [alioth-usb-ncm](../rootfs/overlay/usr/lib/alioth/alioth-usb-ncm) directs the DWC3 interrupt to CPUs 4–6, leaving CPU0 available for UFS completion. Check `/proc/interrupts` and `/proc/irq/*/dwc3/../effective_affinity_list` during transfers. Affinity tuning is optional for USB login.

## Manual slot confirmation

The operator confirms each newly activated slot over SSH. Bootloader retries remain limited until confirmation. Log in over the intended management route, check that systemd reached `multi-user.target`, verify a write to the local Btrfs root and review the running slot before rebooting.

Run these read-only commands as root on the handset.

```bash
systemctl is-active multi-user.target
findmnt -no SOURCE,FSTYPE,OPTIONS /
/usr/lib/alioth/alioth-mark-slot-successful --status
/usr/lib/alioth/alioth-mark-slot-successful --print-active
/usr/lib/alioth/alioth-mark-slot-successful --dry-run
```

For the initial B-slot deployment, expect `_b` and a plan for `boot_b` or an already successful slot. Stop on any failed check or unexpected GPT difference. With explicit authorization to update GPT, mark the running slot and read back its state.

```bash
/usr/lib/alioth/alioth-mark-slot-successful --mark-successful
/usr/lib/alioth/alioth-mark-slot-successful --status
```

Expect `successful=1`, `retry=7` and `unbootable=0` on the active slot with matching backup attributes.

## Boot slot updates

The [A/B trial procedure](slot-updates.md) for paired kernel and root updates requires a USB host for slot activation. It cannot be completed over Wi-Fi alone. The commands below describe the legacy shared-root layout. Never install a different build over the running kernel's module directory when the release strings match.

For an authorized kernel upgrade on an existing Btrfs installation, leave `userdata` in place. Use `boot-image/boot.img` and the complete `modules/lib/modules/<kernelrelease>/` tree from the same `out/<tag>/` build. Read the release from `kbuild/include/config/kernel.release` (for example `7.4.0-2-alioth`).

Install that directory under `/usr/lib/modules/` on the existing root before activating the new slot. Include the dependency indices and retain the previous release for rollback. Use root ownership, mode `0755` for directories and `0644` for files. The rootfs and slot builders use `stage-slot copy-modules` to apply these modes without inheriting build host ownership. After boot, check that `uname -r` matches the staged directory and verify [GPU, VPU and DSP](testing.md#functional-hardware) separately. USB and Wi-Fi use built-in drivers, so working SSH alone cannot confirm module compatibility.

Use the [boot writer](../rootfs/overlay/usr/lib/alioth/alioth-write-boot) only for an authorized update to the inactive slot. Keep it together with the matching `alioth-mark-slot-successful` helper in the same directory. Even with `--yes`, the writer requires a successful running slot with no pending trial. If `androidboot.slot_suffix` is missing from `/proc/cmdline`, check the packaged command line for [a conflicting `root=` argument](research/target-unit.md#slot-confirmation) before retrying.

If confirmation was interrupted, the [backup GPT may have been updated first](https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html). Review both the primary attributes and any backup differences reported by the [slot tool](../rootfs/overlay/usr/lib/alioth/alioth-mark-slot-successful) with `--status`. Repeat the [manual checks](#manual-slot-confirmation) before retrying.
