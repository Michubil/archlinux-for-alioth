# Alioth kernel configuration

Both profiles use little-endian 4 KiB AArch64. The [common fragments](../../config/kernel/) cover base, server, media and security. The [hardware fragment](config/hardware.config) applies to both profiles, while [bringup.config](config/bringup.config) adds diagnostics, the USB gadget serial console (`ttyGS0`) and the `simpledrm` framebuffer console (`tty0`). `production` keeps `CONFIG_VT` off via `allnoconfig`.

## Built-in and module boundaries

| Availability | Components |
| --- | --- |
| Built in | SoC and PMIC providers, UFS/SCSI, GPT, Btrfs, QCA6390, USB2 Type-C/ConfigFS gadget, watchdog and Pstore/Ramoops. Early WLAN needs stock board data and signed cfg80211 files in the initramfs. [Server hardware](server-hardware.md) |
| Accelerator modules | MSM Adreno, Venus, PAS remoteproc, SMEM GLINK, sysmon and FastRPC. MSM display controllers stay disabled. The built-in Type-C HPD bridge selects its KMS helper through the device patch. [Acceleration](acceleration.md) · [HPD patch](patches/0003-drm-bridge-select-kms-helper-for-aux-hpd.patch) |
| Service modules | ZRAM with Zstd, OverlayFS, bridge, veth, TUN, autofs and NFSv4. Copy the matching dependency set for use in a RAM image. |

## Dependency choices

- Keep the native systemd and OCI interfaces, cgroup v2 with eBPF device filtering, namespaces, seccomp and local OverlayFS storage. Retain nftables inet, conntrack, NAT and FIB for Netavark, bridge/veth for rootful networking and TUN for rootless pasta. NFSv4.2 is available for optional NAS mounts after local boot. [systemd requirements](https://github.com/systemd/systemd/blob/main/README#requirements) · [Netavark backend](https://github.com/containers/netavark/blob/main/src/firewall/nft.rs)
- Keep AF_ALG hash/skcipher, MD5 and DES/CBC for the iwd startup probes. Use the signed cfg80211 database. [iwd startup checks](https://kernel.googlesource.com/pub/scm/network/wireless/iwd/+/refs/heads/master/src/main.c)
- Keep Venus with Iris disabled for SM8250 Main 10 decode. Use the DTSI's dedicated CMA pool for the ADSP remote heap. [Accelerator choices](acceleration.md)
- Keep Landlock, Yama, restricted unprivileged kernel logs and BPF, strict mappings, randomization and stack protection. Hardened Usercopy is compiled in with checks off by default until enabled on the kernel command line. ARM32 compatibility, Binder and unused mobile peripherals stay out of the profiles.

## C dialect and diagnostics

Kernel code follows Kbuild's GNU C11 mode. Kbuild treats implicit types, undeclared function calls and non-prototype function declarations as errors. The PM8150B target also rejects missing prior prototypes, GNU designators and unknown warning options. A Clang version that lacks a required diagnostic fails the build. New standalone userspace C tools should select C23 in their own build targets. [Driver build flags](patches/0002-power-supply-add-pm8150b-telemetry.patch#L57)

## Generate from the pinned source

Run `./scripts/build-kernel alioth bringup` or `./scripts/build-kernel alioth production`. The script prepares the pinned worktree and merges base, server, media, security and hardware fragments, then appends bring-up diagnostics when selected. Upstream `merge_config.sh -n -s` resolves dependencies through `allnoconfig` and rejects conflicts, unknown symbols and request mismatches. Edit fragments for changes. The effective configs live at `out/alioth/<tag>/<profile>/kbuild/.config`. [Build guide](../../README.md#构建内核)
