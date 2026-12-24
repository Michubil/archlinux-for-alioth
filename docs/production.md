# Alioth production boot image and Arch Linux ARM rootfs

Build both images on the x86_64 host. Portable service settings live in [rootfs/server](../rootfs/server/), with board-specific [overlays](../devices/alioth/overlay/) and [tools](../devices/alioth/tools/). The [production boot record](../devices/alioth/research/target-unit.md#first-production-boot-on-linux-738) covers Btrfs expansion, systemd, USB SSH and manual B-slot confirmation.

## Host build

Follow the [kernel setup](../README.md#构建内核), [shared image preparation](../README.md#镜像共用依赖) and [production build commands](../README.md#构建生产镜像). Prepare the stock [WLAN files](../devices/alioth/server-hardware.md#firmware-input) and both upstream and stock [accelerator firmware](../devices/alioth/acceleration.md#firmware-staging) under `sources/reference/`.

- For a new production SSH identity, run `ssh-keygen -t mldsa44-ed25519 -f ~/.ssh/K40` once and pass `--ssh-key ~/.ssh/K40.pub`. RAM bring-up uses Ed25519.
- An iwd PSK profile is optional for USB commissioning. The builder preserves its network-specific filename under `/var/lib/iwd/`. Keep private keys and PSK profiles outside the repository.
- The [builder](../scripts/build-rootfs) needs root for loop mounts, Btrfs subvolumes and file ownership. Package installation uses QEMU and the host DNS settings. The installed system uses systemd-resolved.
- Check `zramctl`, `swapon --show` and `sysctl vm.swappiness vm.page-cluster` against the [swap](../devices/alioth/overlay/etc/systemd/zram-generator.conf) and [VM settings](../devices/alioth/overlay/etc/sysctl.d/90-zram.conf) after boot.

## Boot display

The [production initramfs](../initramfs/production/init) writes one black frame through simplefb before waiting for the root partition. The console stays on `ttynull`. The panel can remain powered while black. If the framebuffer is unavailable or the write fails, boot continues and the kernel log records `could not clear the bootloader splash`. Rebuild both the production kernel and boot image to apply this change.

## Offline clock recovery

The PM8150 RTC is a shared seconds counter, not a UTC clock. Like [postmarketOS on Alioth](https://github.com/nasaarmas/pmaports-alioth/blob/HEAD/device-xiaomi-alioth/APKBUILD), keep a per-device calibration on disk. Do not assume another SM8250 board's SDAM cell is available: [SteamOS for Alioth](https://github.com/xmkxabc/steamosforalioth/blob/HEAD/docs/alioth.md) reports a roughly 64-year error with that layout.

The [downstream RTC patch](../devices/alioth/patches/0007-rtc-pm8xxx-keep-alioth-epoch-in-memory.patch) exposes `rtc0/raw_seconds` only on Alioth without a hardware write or persistent offset backend. In that mode `RTC_SET_TIME` changes the driver's in-memory epoch offset, never the PMIC counter. The helper uses util-linux `hwclock --systohc --utc --noadjfile` only in this mode. Reads of `/dev/rtc0`, `since_epoch` and `timedatectl` should report UTC after calibration. The raw value can still correspond to 1970. RAM bring-up has no persistent sample or automatic calibration.

On production systems, `alioth-rtc-save.path` watches the timesyncd synchronization marker. The save service also runs at multi-user startup to cover an earlier sync. It records the raw counter and UTC seconds together in `/var/lib/alioth-rtc/sample`. Before timesyncd starts on the next boot, `alioth-rtc-restore.service` advances the system clock by the elapsed counter time relative to that sample. It skips a missing sample, a backwards counter or a gap over 366 days. The first boot still needs NTP. Do not transfer the sample between phones.

For an existing rootfs, install the [helper](../devices/alioth/tools/alioth-rtc) as `/usr/lib/alioth/alioth-rtc` (0755) and the three `alioth-rtc-*` [units](../devices/alioth/overlay/etc/systemd/system/) under `/etc/systemd/system/`. Update the helper and units together before switching kernels. Reload systemd and enable all three units. Production #3 samples remain compatible. On that kernel the helper only restores system time; it never calls `hwclock`. A kernel-only update does not install the new helper or grant the save unit `CAP_SYS_TIME`. After a synchronized boot, check the sample and compare `date -u` on an offline restart with an independent clock.

## Artifacts

For a new installation, build both images from the same `production` kernel build. If you rebuild the kernel between packaging steps, regenerate both images to keep the kernel and modules in sync. For an installed Btrfs root, follow [boot slot updates](#boot-slot-updates).

Treat the root image as sensitive because it can contain a Wi-Fi PSK. Keep it at mode `0600`. See [artifact paths](../README.md#构建生产镜像) and [stale builds](kernel-build.md#build-artifacts).

## Storage migration and recovery

The image contains one Btrfs filesystem for the existing GPT partition `PARTLABEL=userdata`. It starts at byte zero of that partition. Keep the UFS partition table and its protective MBR in place.

The build uses 4096-byte Btrfs sectors and loop-device logical sectors. It selects `single` data, `dup` metadata, `no-holes`, `free-space-tree` and `block-group-tree`. The root mount uses `compress=zstd:1` and `noatime`. The kernel enables asynchronous discard when the device supports it. [Btrfs format options](https://btrfs.readthedocs.io/en/latest/mkfs.btrfs.html) · [Mount options](https://btrfs.readthedocs.io/en/latest/ch-mount-options.html)

The [Alioth UFS rule](../devices/alioth/overlay/etc/udev/rules.d/80-alioth-ufs.rules) selects `DMA-FQ` on the dedicated UFS IOMMU group. Linux batches translation invalidations to reduce completion latency. DMA translation stays enabled, but the controller can retain access to unmapped pages until the next flush. Check `/sys/bus/platform/devices/1d84000.ufshc/iommu_group/type` after boot. To restore strict invalidation, remove the rule and reboot. Keep the root storage driver bound.

The separate devfreq entry sets a 300 MHz floor to keep [short synchronous reads](../devices/alioth/research/target-unit.md#ufs-active-frequency) in HS-G4. Check `/sys/class/devfreq/1d84000.ufshc/min_freq` for `300000000`. Clock gating and runtime suspend stay enabled. To restore automatic downscaling, remove just the devfreq entry and reboot.

**Writing the Btrfs image to the single shared `userdata` partition overwrites Android's F2FS filesystem and user data.** Selecting slot A changes the boot target and cannot restore the old filesystem. The [partition capture](../devices/alioth/research/target-unit.md) lists separate `boot_a` and `boot_b` partitions and one `userdata`.

Complete [pre-migration checks](testing.md#before-storage-migration) and obtain explicit storage migration authorization before deploying to `userdata`. Preserve Android slot A and the existing filesystem throughout bring-up. Run [P0 stability checks](testing.md#p0-stability-on-the-installed-system) and [P1 workloads](testing.md#functional-hardware) from the installed system.

Use [manual Fastboot entry](bringup.md#recovery) if production fails to boot. Hold **Volume Down + Power** and check `fastboot devices` on the NAS. The [pre-migration B-slot procedure](bringup.md#deploying-to-inactive-slot-b) relies on Android completing startup to restore A's success flag. After migration, treat Android startup on A as unverified.

The [initramfs](../initramfs/production/init) mounts the local Btrfs root independently of ABL’s appended `root=` argument. The earlier `alioth.root=` spelling suppressed the bootloader’s slot suffix on this handset. [B-slot confirmation record](../devices/alioth/research/target-unit.md#slot-confirmation)

Production uses `console=ttynull` to provide `/dev/console` on the headless kernel. On a root mount failure, PID 1 logs to `/dev/kmsg` and requests a reboot after 15 seconds. The `alioth.rescue=1` shell requires an interactive console. The production initramfs has neither ACM nor SSH. Its USB management service starts only after the root handoff.

The kernel requests panic on oops and a 10-second panic timeout. The system configures `RuntimeWatchdogSec=30s`. Verify the watchdog reset, bootloader retry counter and actual fallback destination independently before relying on unattended recovery.

## First boot and services

The production kernel provides `pkcs8_key_parser` for Arch’s boot-time module list. Check `modinfo pkcs8_key_parser` and `sysctl kernel.sysrq` after boot. The default mask of 16 allows keyboard SysRq sync only, matching systemd. Serial SysRq is disabled. Privileged writes to `/proc/sysrq-trigger` bypass the mask.

| Component | Implemented behavior | Evidence to collect on Alioth |
| --- | --- | --- |
| Root filesystem | The [root mount](../devices/alioth/overlay/etc/fstab) uses `x-systemd.growfs` to grow Btrfs to the size of the existing partition at boot. | Check `systemd-growfs-root.service` and the filesystem size independently of Wi-Fi provisioning. |
| [Wi-Fi MAC](../devices/alioth/tools/alioth-provision-wlan) | When `/etc/systemd/network/10-alioth-wlan.link` is missing or empty, read `/wlan_mac.bin` from `PARTLABEL=persist` using ext4 `ro,noload`. Publish the link file atomically. Apply and verify the address if `wlan0` already exists. | Check the file and live MAC. A failed read leaves provisioning pending. On subsequent boots udev applies the saved address when the interface appears. |
| Networking | The [board iwd configuration](../devices/alioth/overlay/etc/iwd/main.conf) preserves the provisioned ath11k interface and disables Wi-Fi power saving. Networkd runs [DHCP on ath11k stations](../devices/alioth/overlay/etc/systemd/network/20-wlan.network). Resolved and timesyncd handle DNS and time sync. | Confirm `iwctl station wlan0 show` finds a station after boot. Verify 5 GHz association, reconnect, power-save state, DNS and time sync without NAS. |
| USB access | On UDC discovery, [usb-gadget.target](https://man7.org/linux/man-pages/man7/systemd.special.7.html) starts [Alioth NCM](../devices/alioth/overlay/etc/systemd/system/alioth-usb-ncm.service). The service retries failed gadget setup after 15 seconds. Networkd matches [the gadget driver and device MAC](../devices/alioth/overlay/etc/systemd/network/30-usb-debug.network) and configures `debug0` at `192.168.77.2/30` with `ConfigureWithoutCarrier=yes`. OpenSSH starts separately. | Verify key login and traffic in both directions with Wi-Fi unavailable. Check delayed attach and reconnect. A TX stall after a successful bind bypasses the service retry. |

The [DWC3 rule](../devices/alioth/overlay/etc/udev/rules.d/80-alioth-usb.rules) batches IOTLB invalidations for the USB controller to reduce NCM interrupt processing. Check that `/sys/bus/platform/devices/a600000.usb/iommu_group/` contains only `a600000.usb` under `devices/` and reports `DMA-FQ` in `type`. The controller can retain DMA access to unmapped pages until the next flush. Remove the USB rule and reboot to restore strict invalidation.

After binding the gadget, [alioth-usb-ncm](../devices/alioth/tools/alioth-usb-ncm) directs the DWC3 interrupt to CPUs 4–6, leaving CPU0 available for UFS completion. Check `/proc/interrupts` and `/proc/irq/*/dwc3/../effective_affinity_list` during transfers. Affinity tuning is optional for USB login.

## Manual slot confirmation

The operator confirms each newly activated production slot over SSH. Bootloader retries remain limited until confirmation. On first boot, log in over USB, check that systemd reached `multi-user.target`, verify a write to the local Btrfs root and review the running slot before rebooting.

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

For paired kernel and root updates, use the [A/B trial procedure](slot-updates.md). It keeps the existing B root at `@` through the first A trial. The commands below describe the legacy shared-root layout. Never install a different build over the running kernel's module directory when the release strings match.

For an authorized kernel upgrade on an existing Btrfs installation, leave `userdata` in place. Use `boot-image/boot.img` and the complete `modules/lib/modules/<kernelrelease>/` tree from the same `out/alioth/<tag>/production/` build. Read the release from `kbuild/include/config/kernel.release`. For tag `v7.4` it is `7.4.0-alioth-production`.

Install that directory under `/usr/lib/modules/` on the existing root before activating the new slot. Include the dependency indices and retain the previous release for rollback. After boot, check that `uname -r` matches the staged directory and verify [GPU, VPU and DSP](testing.md#functional-hardware) separately. USB and Wi-Fi use built-in drivers, so working SSH alone cannot confirm module compatibility.

A kernel-only upgrade leaves networkd rules unchanged. To migrate an existing root, update `20-wlan.network` and `30-usb-debug.network` in `/etc/systemd/network/` from the [Alioth overlay](../devices/alioth/overlay/etc/systemd/network/). Preserve the generated `10-alioth-wlan.link`. If you customized the USB gadget, match `MACAddress=` to `USB_NCM_DEV_MAC` in `/etc/default/alioth-usb-ncm`. Apply on the next planned reboot to avoid interrupting SSH.

Use the [boot writer](../devices/alioth/tools/alioth-write-boot) only for an authorized update to the inactive slot. If `androidboot.slot_suffix` is missing from `/proc/cmdline`, check the packaged command line for [a conflicting `root=` argument](../devices/alioth/research/target-unit.md#slot-confirmation) before retrying.

If confirmation was interrupted, the [backup GPT may have been updated first](https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html). Review both the primary attributes and any backup differences reported by the [slot tool](../devices/alioth/tools/alioth-mark-slot-successful) with `--status`. Repeat the [manual checks](#manual-slot-confirmation) before retrying.
