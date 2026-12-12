# Alioth production boot image and Arch Linux ARM rootfs

Build both images on the x86_64 host. Portable service settings live in [rootfs/server](../rootfs/server/), with board-specific [overlays](../devices/alioth/overlay/) and [tools](../devices/alioth/tools/). The production boot and recovery paths await device acceptance. The [recorded boot](../devices/alioth/research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) used the standalone bring-up initramfs.

## Host build

The [rootfs configuration](../devices/alioth/rootfs.conf) selects the Btrfs sector size, accelerator manifest and board services. After installing packages, the builder applies the portable server files followed by the board overlay, including the [mount table](../devices/alioth/overlay/etc/fstab), [USB network settings](../devices/alioth/overlay/etc/systemd/network/30-usb-debug.network) and first-boot marker. It enables the selected services with `systemctl --root` using each unit's `[Install]` section.

Follow the [kernel setup](../README.md#构建内核), [shared image preparation](../README.md#镜像共用依赖) and [production build commands](../README.md#构建生产镜像). Supply the stock [WLAN](../devices/alioth/server-hardware.md#firmware-input) and [accelerator](../devices/alioth/acceleration.md#firmware-staging) files under `sources/reference/firmware/stock/` using the source paths in the device manifests.

- Pass an SSH public key and an iwd PSK profile named for the network. The builder preserves the profile filename under `/var/lib/iwd/`. Keep private keys and PSK profiles outside the repository.
- The [rootfs builder](../scripts/build-rootfs) requires root for loop devices, mounts, subvolumes and ownership. It installs `btrfs-progs`, `iwd`, `iw`, `python`, `openssh`, `docker` and `docker-compose` in the chroot. The chroot uses the host DNS configuration during installation. The image uses the systemd-resolved stub. The builder checks for an enabled `/proc/sys/fs/binfmt_misc/qemu-aarch64` interpreter before preparing the image.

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

**Writing the Btrfs image to the single shared `userdata` partition overwrites Android's F2FS filesystem and user data.** Selecting slot A changes the boot target and cannot restore the old filesystem. The [partition capture](../devices/alioth/research/target-unit.md) lists separate `boot_a` and `boot_b` partitions and one `userdata`.

Complete [P0 and P1 acceptance](testing.md#device-acceptance) and obtain explicit authorization for storage migration before deploying to `userdata`. During bring-up, preserve Android slot A and the existing filesystem. After migration, recovery requires a bootable environment that can access the new root or restore the intended filesystem. Production recovery on this handset still needs validation.

The [initramfs](../initramfs/production/init) reads the device name from `/etc/device` and requires the [board boot arguments](../devices/alioth/boot.conf) `alioth.root=PARTLABEL=userdata` and `alioth.rootsubvol=@`. It ignores ABL's appended `root=`, mounts Btrfs and uses `switch_root` to start `/sbin/init`.

Production uses `console=ttynull` to provide `/dev/console` on the headless kernel. On a root mount failure, PID 1 logs to `/dev/kmsg` and schedules a reboot after 15 seconds. The `alioth.rescue=1` shell requires a build with an interactive console.

The kernel requests panic on oops and a 10-second panic timeout. The system configures `RuntimeWatchdogSec=30s`. Verify the watchdog reset, bootloader retry counter and actual fallback destination independently before relying on unattended recovery.

## First boot and services

| Component | Implemented behavior | Evidence to collect on Alioth |
| --- | --- | --- |
| [First boot](../devices/alioth/tools/alioth-firstboot) | With `/var/lib/alioth-firstboot-pending` present, expand Btrfs before networking. Read `/wlan_mac.bin` from `PARTLABEL=persist` using ext4 `ro,noload`. Publish `/etc/systemd/network/10-alioth-wlan.link` atomically and reuse it on retries. If `wlan0` already exists, apply and verify the address. | Check filesystem size, the link file and the live MAC. A failed lookup or live address update leaves the marker for the next boot. |
| Networking | Configure `systemd-networkd`, `iwd`, `systemd-resolved` and `systemd-timesyncd` with China and global time servers. The kernel disables Wi-Fi power saving by default and iwd sets `PowerSaveDisable=*`. | Verify 5 GHz association, reconnect, power-save state, DNS and time sync without NAS. |
| USB access | `alioth-usb-ncm.service` waits up to 15 seconds for ConfigFS and the UDC, then binds a gadget using `debug0`, `192.168.77.2/30` and system key-only `sshd`. Disable it with `systemctl disable --now alioth-usb-ncm.service` when appropriate. | Confirm access with Wi-Fi unavailable. |
| [Slot confirmation](../devices/alioth/overlay/etc/systemd/system/alioth-mark-slot.service) | The unit runs after `multi-user.target` and invokes `alioth-mark-slot-successful` to mark the active slot in GPT. | Inspect slot state separately from first-boot, network and Docker health. |

## Boot slot updates

Both tools resolve `boot_a` and `boot_b` by GPT label and check their partition numbers on the same UFS logical unit with 4 KiB sectors. Writes require exactly one active slot in GPT and a matching `androidboot.slot_suffix` in `/proc/cmdline`. Confirm this argument on the handset before relying on automated slot confirmation. Both writers lock `/run/alioth-gpt.lock`.

The [boot writer](../devices/alioth/tools/alioth-write-boot) accepts only the inactive slot. It checks the Android image magic, partition label and size, flushes writes and verifies SHA-256 on read-back.

The [slot confirmation tool](../devices/alioth/tools/alioth-mark-slot-successful) verifies both GPT headers and entry arrays, including their CRCs. It sets the active slot's success bit and retry count, syncing the backup GPT before the primary. After an interruption, inspect both copies with `--status`. A retry skips an updated copy and requires all other entry bits to match. [UEFI GPT update order](https://uefi.org/specs/UEFI/2.10/05_GUID_Partition_Table_Format.html)
