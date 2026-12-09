# Phase 3.3 Alioth RAM boot image

The laptop-built candidate contains Linux `7.3.7-alioth-bringup` and a standalone AArch64 initramfs. Its reference firmware is China Redmi K40 `M2012K11AC`, HyperOS `OS1.0.3.0.TKHCNXM` on Android 13. Bootloader acceptance and device operation are hardware checks. [Stock evidence](../devices/alioth/research/vendor.md#android-boot-image-and-board-selection)

## Boot chain and image format

Use the Alioth community ABL layout with AOSP header v0, 4096-byte pages, kernel field `0x00008000`, ramdisk field `0x01000000` and tags field `0x00000100`. The payloads are `gzip(Image)` followed by one raw DTB, and a separate gzip `newc` archive. Second stage, OS version and patch level are zero. The image is unsigned. The stock release uses header v3 with separate `vendor_boot` and `dtbo`. [Device configuration](../devices/alioth/boot.conf) · [Alioth postmarketOS deviceinfo](https://github.com/nasaarmas/pmaports-alioth/blob/fef537b/device-xiaomi-alioth/deviceinfo) · [SteamOSforAlioth boot results](https://github.com/xmkxabc/steamosforalioth/blob/febf41c9c6fccad3f348bd224c47aad93f324709/docs/alioth-journal.md)

ABL supplies the live FDT, RAM banks, reservations, ramdisk extent and final command line. The candidate leaves its RAM size zero for that handoff and passes `rdinit=/sbin/bringup-init console=ttyGS0 loglevel=7`. ACM appears after ConfigFS setup. Early messages remain in the kernel ring buffer. UART requires a verified controller, pads and voltage. The builder's 128 MiB cap comes from the stock padded image. Stock partitions are 192 MiB boot, 96 MiB vendor_boot and 32 MiB dtbo per slot. Actual temporary-boot limits and relocation depend on the installed ABL. [Board notes](../devices/alioth/README.md#hardware-checks-for-the-first-authorized-boot-phase) · [Alioth Fastboot capture](https://github.com/nasaarmas/pmaports-alioth/blob/fef537b/fastboot_getvar_all.txt) · [Bootloader audit](review-grok-project.md#production-and-hardware)

## Host build and artifacts

Use Arch `android-tools` for `mkbootimg` and `unpack_bootimg`, `wireless-regdb` for the signed database and the [Phase 3.2 LLVM setup](stage-3.2-kernel-build.md) for the kernel. The packer reads the stock WLAN extracts from `sources/reference/firmware/stock/modem-reference/image/qca6390/`. The Alpine v3.25 userspace cache is `out/toolchain/alpine-v3.25/` and supplies static BusyBox `1.38.0-r9`, Dropbear `2026.94-r0` and its AArch64 libraries. [WLAN inputs](../devices/alioth/server-hardware.md#firmware-input-for-the-first-k40-image)

Use an Ed25519 identity in a persistent private directory outside the project. For a new identity, run `ssh-keygen -t ed25519 -f /path/to/private/id_ed25519`. Supply only its public key to the packer.

```bash
scripts/prepare-bringup-userspace
scripts/build-kernel alioth bringup
scripts/build-boot-image alioth /path/to/private/id_ed25519.pub
```

The packer verifies `kernel-build.state` under the release lock before assembly and again before publication. It also holds a shared userspace cache lock during assembly. Rebuild `bringup` if its record is missing or its inputs or artifacts have changed.

The latest image assembly took 2 s. The unpacked payloads matched the packaged inputs. Paths below are relative to `out/alioth/v7.3.7/bringup/boot-image/`.

| Output | Bytes |
| --- | ---: |
| `boot.img` | 11,616,256 |
| `Image.gz-dtb`, with DTB at byte 8,014,169 | 8,134,573 |
| `alioth.dtb` | 120,404 |
| `initramfs.cpio.gz` | 3,474,070 |

`build.log` records the packaging commands and header. `cmdline.txt`, `initramfs-files.txt` and `userspace-packages.txt` record the shipped inputs. The archive contains stock K11A WLAN firmware and signed `wireless-regdb 2026.09.03-1`. The existing matching module tree is one level up under `modules/lib/modules/7.3.7-alioth-bringup/`. The archive itself uses built-in drivers and carries zero modules.

BusyBox PID 1 mounts virtual and RAM filesystems and can enumerate UFS and GPT. The boot scripts leave Android volumes unmounted and slot state alone. The gadget waits for `a600000.usb` and logs failures to the kernel ring buffer. Dropbear listens on `192.168.77.2/30`, accepts the embedded client public key, disables passwords and forwarding, and generates its host key in RAM. ACM provides a direct root shell for a trusted host and cable.

## First hardware session

Use these commands only during an authorized hardware phase. Confirm Android boots, then record SKU, installed firmware, active slot and OTA/snapshot state. Confirm unlocked bootloader Fastboot, the recovery key sequence, v0 temporary-boot support and the active DTBO behavior. A conflicting stock overlay blocks the no-write path. Keep `boot`, `vendor_boot`, `dtbo`, `vbmeta` and slot selection intact. A failed attempt can affect slot metadata, and the other slot may be unavailable during Virtual A/B updates. [AOSP unlock behavior](https://source.android.com/docs/security/features/verifiedboot/device-state) · [Alioth slot observations](https://github.com/ltlly/alioth-kernel-research/blob/master/docs/journey/2026-04-28-phase0-phase1-phase2-journey.md)

Enter bootloader Fastboot with **Volume Down + Power**. Check the read-only variables. Some ABL versions leave the version string blank.

```bash
for var in product is-userspace unlocked version-bootloader current-slot slot-count \
    max-download-size slot-successful:a slot-successful:b slot-unbootable:a slot-unbootable:b; do
    fastboot getvar "$var"
done
```

When prerequisites are met, watch `journalctl -kf` on the host and make one temporary attempt. Confirm a CDC device appears and the shell reports `7.3.7-alioth-bringup`. `OKAY` is the Fastboot command response.

```bash
fastboot boot out/alioth/v7.3.7/bringup/boot-image/boot.img
```

Use `ip -br link` to find the host NCM interface with MAC `02:4b:34:30:00:01`. Substitute the actual interface and the private key corresponding to the embedded public key. Use a fresh known-hosts file per RAM boot. The client profile requires `mlkem768x25519-sha256` for key exchange and uses the Ed25519 identity for login. Add `-v` to confirm negotiation. [Client profile](../devices/alioth/config/bringup-ssh.conf)

```bash
usb_if=enx024b34300001
sudo ip link set dev "$usb_if" up
sudo ip addr replace 192.168.77.1/30 dev "$usb_if"
ssh_state=$(mktemp -d /tmp/k40-ssh-session.XXXXXX)
ssh -F devices/alioth/config/bringup-ssh.conf \
    -o UserKnownHostsFile="$ssh_state/known_hosts" -i /path/to/private/id_ed25519 alioth-bringup
```

For ACM, use `picocom --baud 115200 /dev/ttyACM0` with the actual node and press Enter. Collect the live log and UFS identity without mounting Android partitions. Pstore can show records from a prior boot. Ramoops retention across resets requires hardware confirmation.

```sh
uname -r
cat /proc/cmdline /proc/mounts
dmesg
ls /sys/class/udc /sys/class/typec /sys/class/block /sys/fs/pstore
cat /proc/partitions
for disk in /sys/block/sd*; do
    [ -e "$disk/device/model" ] || continue
    printf '%s\n' "$disk"
    cat "$disk/device/vendor" "$disk/device/model" "$disk/size"
done
```

Later acceleration checks use matching firmware and modules, `/dev/dri/`, `v4l2-ctl --list-devices` and `/sys/class/remoteproc/`. [Accelerator acceptance](../devices/alioth/acceleration.md#first-hardware-checks)

## Recovery decisions

- With a responsive shell, capture live logs and use `reboot` or `poweroff` through BusyBox init. If only SSH fails, use ACM.
- If Fastboot stays connected, capture the USB log and reread slot state before using `fastboot reboot` to return to the confirmed installed system.
- If Fastboot disconnects and neither CDC interface appears, retain host logs. The live kernel ring is unavailable from the host. A headless black screen is expected. For an unresponsive handset, Xiaomi documents holding Power for more than 10 seconds, then use Volume Down + Power for bootloader Fastboot. [Xiaomi recovery guidance](https://www.mi.com/pk/support/faq/details/KA-550626/)
- Stop on a changed slot, restart loop or missing recovery interface. Preserve Fastboot and host output before another recovery decision.
