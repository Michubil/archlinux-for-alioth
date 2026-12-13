# Alioth production boot image and Arch Linux ARM rootfs

Build both images on the x86_64 host. Portable service settings live in [rootfs/server](../rootfs/server/), with board-specific [overlays](../devices/alioth/overlay/) and [tools](../devices/alioth/tools/). The [production boot record](../devices/alioth/research/target-unit.md#first-production-boot-on-linux-738) covers Btrfs expansion, systemd, USB SSH and manual B-slot confirmation.

## Host build

The [rootfs configuration](../devices/alioth/rootfs.conf) selects the Btrfs sector size, accelerator manifest and board services. After installing packages, the builder uses the [same installation plan as CI](../scripts/lib/rootfs) for server files, board files and tools. Each destination has one owner. The board overlay supplies the [mount table](../devices/alioth/overlay/etc/fstab), [iwd settings](../devices/alioth/overlay/etc/iwd/main.conf) and [USB network settings](../devices/alioth/overlay/etc/systemd/network/30-usb-debug.network). The builder enables the selected services with `systemctl --root` using each unit's `[Install]` section.

Follow the [kernel setup](../README.md#构建内核), [shared image preparation](../README.md#镜像共用依赖) and [production build commands](../README.md#构建生产镜像). Prepare the stock [WLAN files](../devices/alioth/server-hardware.md#firmware-input) and both upstream and stock [accelerator firmware](../devices/alioth/acceleration.md#firmware-staging) under `sources/reference/`.

- Pass `--ssh-key` with exactly one OpenSSH public key (ML-DSA-44 + Ed25519, Ed25519, RSA or NIST ECDSA). For a dedicated production key, run `ssh-keygen -t mldsa44-ed25519 -f ~/.ssh/K40` once and pass `~/.ssh/K40.pub` to the builder. Bring-up requires Ed25519. Both builders validate the key with `ssh-keygen` and install only the algorithm and key data in `/root/.ssh/authorized_keys` with mode `0600`.
- An iwd PSK profile is optional for USB commissioning. The builder preserves its network-specific filename under `/var/lib/iwd/`. Keep private keys and PSK profiles outside the repository.
- The [rootfs builder](../scripts/build-rootfs) requires root for loop devices, mounts, subvolumes and ownership. It installs `btrfs-progs`, `iwd`, `iw`, `python`, `openssh`, `docker`, `docker-compose`, `nano` and `zram-generator` in the chroot. It removes unneeded `dhcpcd`, `netctl`, `net-tools`, `ex-vi-compat` and `mkinitcpio` packages and their unused dependencies. The chroot uses the host DNS configuration during installation. The image uses the systemd-resolved stub. The builder checks for an enabled `/proc/sys/fs/binfmt_misc/qemu-aarch64` interpreter before preparing the image.
- At boot, systemd generates `dev-zram0.swap` from the [ZRAM configuration](../devices/alioth/overlay/etc/systemd/zram-generator.conf). The 8 GiB handset uses 4 GiB of logical swap with Zstd and priority 100. The [VM settings](../devices/alioth/overlay/etc/sysctl.d/90-zram.conf) favor compressing cold anonymous pages to preserve the file cache on slow UFS. Check `zramctl`, `swapon --show` and `sysctl vm.swappiness vm.page-cluster` after boot.

## Artifacts

Build both images from the same `production` kernel build. If you rebuild the kernel between packaging steps, regenerate both images to keep the kernel and modules in sync.

The rootfs builder uses a private staging directory for the image and mounts. It publishes the root image with mode `0600` because it can contain a Wi-Fi PSK. Publication follows unmounting and [rechecking the kernel build](kernel-build.md#build-artifacts). Paths are relative to `out/alioth/<tag>/production/`.

| Artifact | Contents |
| --- | --- |
| `boot-image/boot.img` | AOSP header v0, `BOOT_RAMDISK_OFFSET=0x02000000`, kernel with appended DTB, BusyBox initramfs and early K11A WLAN firmware |
| `rootfs/archlinux-alioth-btrfs.img` | Btrfs with 4096-byte sectors and subvolumes `@`, `@home`, `@var-log`, `@snapshots`. The official `ArchLinuxARM-aarch64-latest.tar.gz` supplies the base system. The build adds matching kernel modules, WLAN and accelerator firmware, services and device tools. |

## Storage migration and recovery

The image contains one Btrfs filesystem for the existing GPT partition `PARTLABEL=userdata`. It starts at byte zero of that partition. Keep the UFS partition table and its protective MBR in place.

The build uses 4096-byte Btrfs sectors and loop-device logical sectors. It selects `single` data, `dup` metadata, `no-holes`, `free-space-tree` and `block-group-tree`. The root mount uses `compress=zstd:1` and `noatime`. The kernel enables asynchronous discard when the device supports it. [Btrfs format options](https://btrfs.readthedocs.io/en/latest/mkfs.btrfs.html) · [Mount options](https://btrfs.readthedocs.io/en/latest/ch-mount-options.html)

The [Alioth UFS rule](../devices/alioth/overlay/etc/udev/rules.d/80-alioth-ufs.rules) selects `DMA-FQ` on the dedicated UFS IOMMU group. Linux batches translation invalidations to reduce completion latency. DMA translation stays enabled, but the controller can retain access to unmapped pages until the next flush. Check `/sys/bus/platform/devices/1d84000.ufshc/iommu_group/type` after boot. To restore strict invalidation, remove the rule and reboot. Keep the root storage driver bound.

The separate devfreq entry sets a 300 MHz floor to keep [short synchronous reads](../devices/alioth/research/target-unit.md#ufs-active-frequency) in HS-G4. Check `/sys/class/devfreq/1d84000.ufshc/min_freq` for `300000000`. Clock gating and runtime suspend stay enabled. To restore automatic downscaling, remove just the devfreq entry and reboot.

**Writing the Btrfs image to the single shared `userdata` partition overwrites Android's F2FS filesystem and user data.** Selecting slot A changes the boot target and cannot restore the old filesystem. The [partition capture](../devices/alioth/research/target-unit.md) lists separate `boot_a` and `boot_b` partitions and one `userdata`.

Complete [pre-migration checks](testing.md#before-storage-migration) and obtain explicit storage migration authorization before deploying to `userdata`. Preserve Android slot A and the existing filesystem throughout bring-up. Run [P0 stability checks](testing.md#p0-stability-on-the-installed-system) and [P1 workloads](testing.md#functional-hardware) from the installed system.

Use [manual Fastboot entry](bringup.md#recovery) if production fails to boot. Hold **Volume Down + Power** and check `fastboot devices` on the NAS. The [pre-migration B-slot procedure](bringup.md#deploying-to-inactive-slot-b) relies on Android completing startup to restore A's success flag. After migration, treat Android startup on A as unverified.

The [initramfs](../initramfs/production/init) reads the device name from `/etc/device` and requires the [board boot arguments](../devices/alioth/boot.conf) `alioth.rootdev=PARTLABEL=userdata` and `alioth.rootsubvol=@`. It ignores ABL's appended `root=`, mounts Btrfs and uses `switch_root` to start `/sbin/init`.

Keep the substring `root=` out of the packaged command line, including argument names. The [Qualcomm ABL code](https://gitlab.com/Codeaurora/abl_tianocore_edk2/blob/797918c3bf59e2d65b4acb2acdfd6883a0605ee1/QcomModulePkg/Library/BootLib/UpdateCmdLine.c) checks for this substring when deciding whether to append `androidboot.slot_suffix`. Leave the suffix to the bootloader so the running slot can be checked independently against GPT.

Production uses `console=ttynull` to provide `/dev/console` on the headless kernel. On a root mount failure, PID 1 logs to `/dev/kmsg` and requests a reboot after 15 seconds. The `alioth.rescue=1` shell requires an interactive console. The production initramfs has neither ACM nor SSH. Its USB management service starts only after the root handoff.

The kernel requests panic on oops and a 10-second panic timeout. The system configures `RuntimeWatchdogSec=30s`. Verify the watchdog reset, bootloader retry counter and actual fallback destination independently before relying on unattended recovery.

## First boot and services

| Component | Implemented behavior | Evidence to collect on Alioth |
| --- | --- | --- |
| Root filesystem | The [root mount](../devices/alioth/overlay/etc/fstab) uses `x-systemd.growfs` to grow Btrfs to the size of the existing partition at boot. | Check `systemd-growfs-root.service` and the filesystem size independently of Wi-Fi provisioning. |
| [Wi-Fi MAC](../devices/alioth/tools/alioth-provision-wlan) | When `/etc/systemd/network/10-alioth-wlan.link` is missing or empty, read `/wlan_mac.bin` from `PARTLABEL=persist` using ext4 `ro,noload`. Publish the link file atomically. Apply and verify the address if `wlan0` already exists. | Check the file and live MAC. A failed read leaves provisioning pending. On subsequent boots udev applies the saved address when the interface appears. |
| Networking | The [board iwd configuration](../devices/alioth/overlay/etc/iwd/main.conf) preserves the provisioned ath11k interface and disables Wi-Fi power saving. Networkd, resolved and timesyncd handle IP, DNS and time sync. | Confirm `iwctl station wlan0 show` finds a station after boot. Verify 5 GHz association, reconnect, power-save state, DNS and time sync without NAS. |
| USB access | On UDC discovery, [usb-gadget.target](https://man7.org/linux/man-pages/man7/systemd.special.7.html) starts [Alioth NCM](../devices/alioth/overlay/etc/systemd/system/alioth-usb-ncm.service). The service retries failed gadget setup after 15 seconds. Networkd configures `debug0` at `192.168.77.2/30` with `ConfigureWithoutCarrier=yes`. OpenSSH starts separately. | Verify key login and traffic in both directions with Wi-Fi unavailable. Check delayed attach and reconnect. A TX stall after a successful bind bypasses the service retry. |

The [DWC3 rule](../devices/alioth/overlay/etc/udev/rules.d/80-alioth-usb.rules) batches IOTLB invalidations for the USB controller to reduce NCM interrupt processing. Check that `/sys/bus/platform/devices/a600000.usb/iommu_group/` contains only `a600000.usb` under `devices/` and reports `DMA-FQ` in `type`. The controller can retain DMA access to unmapped pages until the next flush. Remove the USB rule and reboot to restore strict invalidation.

After binding the gadget, [alioth-usb-ncm](../devices/alioth/tools/alioth-usb-ncm) directs the DWC3 interrupt to CPUs 4–6, leaving CPU0 available for UFS completion. Check `/proc/interrupts` and `/proc/irq/*/dwc3/../effective_affinity_list` during transfers. Affinity tuning is optional for USB login.

## Manual slot confirmation

The operator confirms each newly activated production slot over SSH. Bootloader retries remain limited until confirmation. On first boot, log in over USB, check that systemd reached `multi-user.target`, verify a write to the local Btrfs root and review the running slot before rebooting. [Image checks](../scripts/check-image-inputs) require packaged callers to specify a read-only mode directly alongside the slot tool name.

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

Both tools resolve `boot_a` and `boot_b` by GPT label and check their partition numbers on the same UFS logical unit with 4 KiB sectors. Writes require exactly one active slot in GPT and a matching `androidboot.slot_suffix` in `/proc/cmdline`. Both writers lock `/run/alioth-gpt.lock`. If the suffix is missing, check the packaged command line for `root=` before retrying. [B-slot confirmation on Alioth](../devices/alioth/research/target-unit.md#slot-confirmation)

The [boot writer](../devices/alioth/tools/alioth-write-boot) accepts only the inactive slot. It checks the Android image magic, partition label and size, flushes writes and verifies SHA-256 on read-back.

The [slot confirmation tool](../devices/alioth/tools/alioth-mark-slot-successful) verifies both GPT headers and entry arrays, including their CRCs. It sets the active slot's success bit and retry count, syncing the backup GPT before the primary. After an interruption, `--status` reports primary slot attributes and logs differing backup attributes. Use `--dry-run` to check the running slot and compare both arrays under the planned update. A retry skips an updated copy and requires all other entry bits to match. [UEFI GPT update order](https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html)
