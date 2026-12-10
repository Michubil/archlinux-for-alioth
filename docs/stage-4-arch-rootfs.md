# Stage 4: Native Arch Linux ARM Btrfs rootfs and production boot image

This stage separates portable Arch Linux ARM server configuration (`rootfs/server/`) from Alioth hardware adaptation (`devices/alioth/{overlay,tools}/`) and produces two deployable artifacts on the x86_64 host:

1. **Production boot image** (`out/alioth/<tag>/production/boot-image/boot.img`): AOSP header v0, `BOOT_RAMDISK_OFFSET=0x02000000`, `7.3.7-alioth-production` `Image.gz-dtb`, minimal BusyBox `switch_root` initramfs (`initramfs/production/init`), and early K11A WLAN firmware.
2. **Arch Linux ARM Btrfs rootfs image** (`out/alioth/<tag>/production/rootfs/archlinux-alioth-btrfs.img`): 4096-byte sector Btrfs filesystem (`@`, `@home`, `@var-log`, `@snapshots`) populated from official `ArchLinuxARM-aarch64-latest.tar.gz` with production kernel modules, stock WLAN and acceleration firmware, systemd networking (`systemd-networkd` + `iwd` + `systemd-timesyncd` with China/global NTP servers), key-only `sshd`, hardware watchdog (`RuntimeWatchdogSec=30s`), QCA6390 Wi-Fi power-save disabled (`# CONFIG_CFG80211_DEFAULT_PS is not set` + udev `iw`), and Alioth first-boot / A/B slot tools.

## Key Alioth design invariants

- **ABL command-line override protection**: Alioth ABL appends `rootwait ro init=/init` after the image command line. `initramfs/production/init` resolves `alioth.root=PARTLABEL=userdata` and `alioth.rootsubvol=@` ahead of `root=`, and always hands off to `/newroot/sbin/init` (`systemd`).
- **Unattended boot recovery**: If mounting root fails, `initramfs/production/init` logs partition diagnostics and reboots after 15 s (unless `alioth.rescue=1` is set). Combined with `CONFIG_PANIC_ON_OOPS=y`, `CONFIG_PANIC_TIMEOUT=10`, and `qcom_wdt`, failed boots decrement the slot's GPT `retry-count` and fall back to the intact slot.
- **First-boot order (`alioth-firstboot`)**: Runs once on initial boot before networking starts:
  1. Expands the Btrfs root filesystem (`btrfs filesystem resize max /`) to fill `userdata`.
  2. Mounts `PARTLABEL=persist` (`/dev/sda22`, ext4) read-only, parses `/wlan_mac.bin`, and writes `/etc/systemd/network/10-alioth-wlan.link` for `ath11k_pci`.
  3. Marks the active A/B GPT boot slot `successful` via `alioth-mark-slot-successful` (preventing ABL from marking the slot unbootable after 6–7 reboots).
  4. Removes `/var/lib/alioth-firstboot-pending`.
- **Emergency USB NCM fallback (`alioth-usb-ncm.service`)**: Independent, toggleable `Type=oneshot` systemd unit that binds a ConfigFS NCM gadget (`debug0`, `192.168.77.2/30` via `systemd-networkd`) with a bounded 15 s UDC wait timeout and reuses system key-only `sshd` (disable anytime with `systemctl disable --now alioth-usb-ncm.service`).
- **On-device kernel updates**: `alioth-write-boot` validates the `ANDROID!` header and size, writes `boot_a`/`boot_b` directly, flushes block buffers, and verifies read-back SHA-256 before reboot. `alioth-mark-slot.service` marks the newly booted slot successful once `multi-user.target` is reached.

## Host build commands

```bash
# 1. Build production kernel and pack production boot.img
./scripts/prepare-bringup-userspace
./scripts/build-kernel alioth production
./scripts/build-production-boot-image alioth

# 2. Build Arch Linux ARM Btrfs rootfs image
# Optional: install qemu-user-static qemu-user-static-binfmt on the Arch host
# so pacman installs btrfs-progs, iwd, iw, python, openssh, docker, and docker-compose inside the image.
sudo ./scripts/build-rootfs alioth \
    --ssh-key /path/to/id_ed25519.pub \
    --wifi-psk /path/to/your-network.psk
```

Keep Wi-Fi PSK profiles and SSH private keys strictly outside the Git repository. Deploy to `userdata` only during an explicitly authorized storage-switch phase after P0/P1 hardware acceptance is complete.
