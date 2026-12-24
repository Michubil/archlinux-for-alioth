# Alioth bring-up and recovery

The bring-up image runs from RAM and provides SSH over USB NCM and a serial console over USB ACM. Flashing it changes the boot partition. The procedure below assumes Android still owns `userdata`. For an installed Linux system, see [production updates](production.md#boot-slot-updates).

## Boot chain and image format

The [board configuration](../devices/alioth/boot.conf) defines the AOSP v0 header and payload offsets. The kernel payload contains `gzip(wrapper + Image)` followed by the raw DTB. The separate gzip `newc` initramfs starts 32 MiB from the base so the decompressed kernel fits. The [packer](../scripts/lib/boot-image) checks the payload sizes and compares the unpacked contents.

Both profiles use a [wrapper](../scripts/wrap-arm64-image) following the [arm64 boot protocol](https://docs.kernel.org/arch/arm64/booting.html) and the [arm64 maintainers' suggestion](https://www.spinics.net/lists/kernel/msg5873936.html). Its header advertises +512 KiB. A single unconditional branch skips 1.5 MiB to the unchanged Linux Image, preserving the live FDT pointer in x0. The effective size includes the prefix and BSS. Linux has 30 MiB before the ramdisk. This is a non-EFI path only.

Verify the decompressed payload and then check `/proc/iomem` as root on the handset. With the same ABL base, expect `Kernel code` at `0xa0200000` and no `Kernel image misaligned at boot` in the current kernel log. A matching Android header alone is not proof of placement.

ABL supplies the live FDT, RAM banks, reservations, ramdisk extent and final command line. The [RAM boot arguments](../scripts/lib/boot-args) enable early panel output via simpledrm, an ACM console after ConfigFS binds, and warm restarts for Ramoops retention.

The installed Alioth ABL blocks `fastboot boot` while the active slot retains its stock DTBO. The verified path loads the kernel and initramfs from slot B, then runs entirely in RAM. The first successful boot used an erased `dtbo_b` and preserved Android on slot A. [Boot evidence](../devices/alioth/research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup)

## Host build and artifacts

Complete the [build setup](kernel-build.md#host-setup-and-build-options) and [boot image prerequisites](kernel-build.md#boot-image-prerequisites). Keep the Ed25519 private key outside the repository. Supply the public key to the packer.

```bash
./scripts/build-kernel alioth bringup
./scripts/build-boot-image alioth /path/to/private/id_ed25519.pub
```

Find `boot.img`, the kernel payload, DTB, initramfs, build log and package list in `out/alioth/<tag>/bringup/boot-image/`. The initramfs relies on built-in drivers and includes the K11A WLAN firmware and signed regulatory database.

BusyBox PID 1 mounts virtual and RAM filesystems. Inspect the enumerated UFS partitions with `cat /proc/partitions` from the RAM shell. The packer copies the [board USB settings](../devices/alioth/overlay/etc/default/alioth-usb-ncm) into `/etc/default/alioth-usb-ncm`. Both profiles use the [same ConfigFS helper](../devices/alioth/tools/alioth-usb-ncm). The gadget waits for `a600000.usb` and binds composite USB NCM (`192.168.77.2/30`, key-only Dropbear SSH) and ACM (`/dev/ttyACM0`, direct root shell). ACM starts independently while the NCM script waits for the first carrier event and a stable carrier-up count.

## Deploying to inactive slot B

Connect the phone to a Linux host with a USB data cable. Run Fastboot on that host. If you built the image elsewhere, transfer the selected `boot.img` first. The same cable carries NCM and ACM after boot.

Before each write, verify the current device state. Slot A must be active, bootable and marked successful, and B must be inactive. In bootloader Fastboot, check for `a`, `no` and `yes`, respectively, from these queries.

```bash
fastboot getvar current-slot
fastboot getvar slot-unbootable:a
fastboot getvar slot-successful:a
```

Stop if the slot state is unknown or differs. Preserve all slot A partitions. Confirm the [bring-up build](#host-build-and-artifacts) succeeded for the pinned tag in [device.conf](../devices/alioth/device.conf).

On this handset, `fastboot --set-active=a` clears the success flag for A. Let Android on A finish booting and mark itself successful. Return to Fastboot and repeat the three checks before updating B.

### Initial setup

If slot B still contains its stock DTBO and erasure is explicitly authorized, run `fastboot erase dtbo_b`. The [first bring-up record](../devices/alioth/research/target-unit.md) documents this step on the target handset. Skip it for updates while `dtbo_b` remains erased.

### Install or update the image

With `dtbo_b` already erased, run this from the directory containing the selected image on the USB host.

```bash
fastboot flash boot_b ./boot.img
```

After a successful write, switch slots and reboot when those actions are authorized.

```bash
fastboot --set-active=b
fastboot reboot
```

For an authorized remote update from rooted Android on slot A, confirm the same slot conditions using `bootctl` and confirm that `dtbo_b` was already erased. Transfer the bring-up image and use `adb shell su` to write it to `/dev/block/by-name/boot_b` with `dd`. After a successful write, use `bootctl set-active-boot-slot 1` and reboot within the approved scope.

## Connecting over USB

On the USB host, find the NCM interface by its MAC address and assign `192.168.77.1/30`.

```bash
usb_if=$(ip -br link | awk '$3 == "02:4b:34:30:00:01" {print $1}')
sudo ip addr replace 192.168.77.1/30 dev "$usb_if"
sudo ip link set dev "$usb_if" up
```

From the repository root on the USB host, connect using the key selected at build time. The RAM environment generates a new host key on each boot. Reuse the session directory until the next reboot.

```bash
ssh_state=$(mktemp -d /tmp/k40-ssh-session.XXXXXX)
ssh -F devices/alioth/config/bringup-ssh.conf \
    -o UserKnownHostsFile="$ssh_state/known_hosts" -i /path/to/private/id_ed25519 alioth-bringup
```

For the ACM serial console, run `picocom --baud 115200 /dev/ttyACM0` on the USB host and press Enter.

If NCM receives packets but its transmit count stays at zero, check `cat /proc/net/dev` over ACM. On the handset, cycle only the debug interface and check the address before retrying SSH.

```sh
ip link set dev debug0 down
ip link set dev debug0 up
ip addr show dev debug0
```

After a warm restart, check `/sys/fs/pstore/` for `console-ramoops-0` and `dmesg-ramoops-0`. Compare the previous boot's timestamps with the captured log. A cold restart can clear these records.

## Factory Wi-Fi address in RAM

The first mainline boot registered `wlan0` with an all-zero address. During an authorized Wi-Fi session, use the RAM shell over USB before starting wireless authentication. The [factory address reader](../devices/alioth/tools/alioth-wlan-mac) mounts `persist` with `ro,noload`, reads `/wlan_mac.bin` and unmounts it before returning the address.

```sh
(
    set -e
    mac=$(alioth-wlan-mac)
    ip link set dev wlan0 address "$mac"
    test "$(cat /sys/class/net/wlan0/address)" = "$mac"
    echo 'Factory WLAN address verified'
)
```

The interface change lasts until reboot. Verify persistent provisioning, 5 GHz association, traffic and reconnect on the [installed system](testing.md#functional-hardware).

## Recovery

- **Return to Android before storage migration**. With slot A intact and the Android F2FS `userdata` still in place, hold **Volume Down + Power** to enter bootloader Fastboot. For an authorized switch and reboot, run `fastboot --set-active=a` followed on success by `fastboot reboot`. After migration, see [recovery limits](production.md#storage-migration-and-recovery).
- If `getvar:max-download-size` returns `GetVar Variable Not found`, an authorized `fastboot reboot bootloader` can restore the UEFI Fastboot session. Recheck slot state before flashing.
- For an authorized restart of an unresponsive handset, hold **Power** for over 10 seconds, then **Volume Down + Power** for bootloader Fastboot. The bring-up kernel displays early diagnostics via `simpledrm` (`tty0`).
