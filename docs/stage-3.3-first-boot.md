# Phase 3.3 Alioth bring-up boot image

The laptop-built bring-up image contains Linux `7.3.7-alioth-bringup` and a standalone AArch64 initramfs verified on the target China Redmi K40 (`M2012K11AC`, `OS1.0.3.0.TKHCNXM` firmware). [Target unit capture](../devices/alioth/research/target-unit.md)

## Boot chain and image format

Verified ABL layout: AOSP header v0, 4096-byte pages, kernel offset `0x00008000`, ramdisk offset `0x02000000` (32 MiB, required to clear the ~18.5 MiB uncompressed `Image`), and tags offset `0x00000100`. The payloads are `gzip(Image)` followed by the raw `sm8250-xiaomi-alioth.dtb`, and a separate gzip `newc` initramfs. Second stage, OS version and patch level are zero, and the image is unsigned. [Device configuration](../devices/alioth/boot.conf)

ABL supplies the live FDT, RAM banks, reservations, ramdisk extent and final command line. The image passes `rdinit=/sbin/bringup-init console=tty0 console=ttyGS0 loglevel=7`, giving early boot output on the panel via `simpledrm` (`tty0`) and a root shell on USB ACM (`ttyGS0`) once ConfigFS binds. On the target handset's ABL, `boot_a`/`boot_b` are 192 MiB and `max-download-size` is 768 MiB; the packer enforces a 128 MiB cap (`BOOT_MAX_BYTES`).

No-write `fastboot boot` is blocked by the installed Alioth ABL while the active slot holds its stock `dtbo`. Booting mainline requires flashing the inactive slot (`boot_b`) with its `dtbo_b` erased while leaving the working Android slot (`a`) intact.

## Host build and artifacts

Use Arch `android-tools` for `mkbootimg` and `unpack_bootimg`, `wireless-regdb` for the signed database and the [Phase 3.2 LLVM setup](stage-3.2-kernel-build.md) for the kernel. The packer reads the stock WLAN extracts from `sources/reference/firmware/stock/modem-reference/image/qca6390/`. The Alpine v3.25 userspace cache is `out/toolchain/alpine-v3.25/` and supplies static BusyBox `1.38.0-r9`, Dropbear `2026.94-r0` and its AArch64 libraries. [WLAN inputs](../devices/alioth/server-hardware.md#firmware-input)

Use an Ed25519 identity in a persistent private directory outside the project. For a new identity, run `ssh-keygen -t ed25519 -f /path/to/private/id_ed25519`. Supply only its public key to the packer.

```bash
scripts/prepare-bringup-userspace
scripts/build-kernel alioth bringup
scripts/build-boot-image alioth /path/to/private/id_ed25519.pub
```

The packer verifies `kernel-build.state` under the release lock before assembly and again before publication, holds a shared userspace cache lock during assembly, and round-trips `boot.img` through `unpack_bootimg`. Outputs live under `out/alioth/v7.3.7/bringup/boot-image/` (`boot.img`, `Image.gz-dtb`, `alioth.dtb`, `initramfs.cpio.gz`, `build.log`, `cmdline.txt`, `initramfs-files.txt`, `userspace-packages.txt`). The initramfs uses built-in drivers with stock K11A WLAN firmware and signed `regulatory.db` / `regulatory.db.p7s`, and carries zero modules.

BusyBox PID 1 mounts virtual and RAM filesystems and enumerates UFS without mounting Android volumes or changing slot state. The gadget waits for `a600000.usb` and binds composite USB NCM (`192.168.77.2/30`, key-only Dropbear SSH) and ACM (`/dev/ttyACM0`, direct root shell).

## Deploying to inactive slot B

Always verify slot A integrity (`slot-successful:a: yes`, `slot-unbootable:a: no`) and never write slot A partitions.

- **Via Fastboot** (initial slot B setup, once `dtbo_b` is erased):
  ```bash
  fastboot erase dtbo_b
  fastboot flash boot_b out/alioth/v7.3.7/bringup/boot-image/boot.img
  fastboot --set-active=b
  fastboot reboot
  ```
- **Remotely from rooted Android slot A (`adb shell su`)**:
  Push `boot.img` to the device, write it to `/dev/block/by-name/boot_b` with `dd` (`dtbo_b` already erased), switch active slot with `bootctl set-active-boot-slot 1`, and reboot.

## Connecting over USB

On the USB host, find the NCM interface with MAC `02:4b:34:30:00:01` (`ip -br link`) and assign `192.168.77.1/30`:

```bash
usb_if=enp3s0f0u10
sudo ip addr replace 192.168.77.1/30 dev "$usb_if"
sudo ip link set dev "$usb_if" up
ssh_state=$(mktemp -d /tmp/k40-ssh-session.XXXXXX)
ssh -F devices/alioth/config/bringup-ssh.conf \
    -o UserKnownHostsFile="$ssh_state/known_hosts" -i /path/to/private/id_ed25519 alioth-bringup
```

For the ACM serial console, open `/dev/ttyACM0` at `115200` baud (`picocom --baud 115200 /dev/ttyACM0`) and press Enter.

## Recovery

- **Return to Android from Fastboot**: hold **Volume Down + Power** to enter Bootloader Fastboot, then run `fastboot --set-active=a && fastboot reboot`.
- **Glitched Fastboot session** (e.g., `getvar:max-download-size` returning `GetVar Variable Not found`): run `fastboot reboot bootloader` to re-enter clean UEFI Fastboot before flashing.
- **Unresponsive handset**: hold **Power** for >10 s, then **Volume Down + Power** for Bootloader Fastboot. Early boot diagnostics are visible directly on the screen via `simpledrm` (`tty0`).
