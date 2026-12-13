# Alioth kernel build and configuration

## Host setup and build options

Follow the [Arch x86_64 setup and build commands](../README.md#构建内核). When upgrading, fetch the official Linux Stable tag into `sources/linux/` and update `KERNEL_SERIES`, `KERNEL_TAG` and `KERNEL_COMMIT` together in [device.conf](../devices/alioth/device.conf). Both CI and local builds verify the tag's commit.

The [build script](../scripts/build-kernel) sets `ARCH=arm64 LLVM=1 LLVM_IAS=1` and `LOCALVERSION=-alioth-$profile`. The default is 16 jobs. Set `JOBS` to override it or `CCACHE=1` to use `CC="ccache clang"`.

## Kernel profiles

Both profiles use little-endian 4 KiB AArch64. The [common fragments](../config/kernel/) cover base, server, media and security. The [hardware fragment](../devices/alioth/config/hardware.config) applies to both profiles, while [bringup.config](../devices/alioth/config/bringup.config) adds diagnostics, the USB ACM function and serial console (`ttyGS0`) and the `simpledrm` framebuffer console (`tty0`). `production` keeps `CONFIG_VT` off via `allnoconfig`.

### Built-in and module boundaries

| Availability | Components |
| --- | --- |
| Built in | SoC and PMIC providers, UFS/SCSI, GPT, Btrfs, EXT4 (for read-only `persist`), QCA6390 (`# CONFIG_CFG80211_DEFAULT_PS is not set`), USB2 Type-C/ConfigFS NCM gadget, watchdog, Pstore/Ramoops, and panic auto-reboot (`CONFIG_PANIC_ON_OOPS=y`, `CONFIG_PANIC_TIMEOUT=10`). Early WLAN needs stock board data and signed cfg80211 files in the initramfs. [Server hardware](../devices/alioth/server-hardware.md) |
| Accelerator modules | MSM Adreno (with GMU wake-up and VM fence timeout fixes), Venus, PAS remoteproc, SMEM GLINK, sysmon and FastRPC. MSM display controllers stay disabled. The built-in Type-C HPD bridge selects its KMS helper through the device patch. [Acceleration](../devices/alioth/acceleration.md) · [HPD patch](../devices/alioth/patches/0003-drm-bridge-select-kms-helper-for-aux-hpd.patch) |
| Service modules | ZRAM with Zstd, OverlayFS, bridge, veth, TUN, autofs and NFSv4. Copy the matching dependency set for use in a RAM image. |

### Dependency choices

- Both boot images use gzip initramfs archives. Alioth selects GPT partition parsing and disables the DOS partition parser. The server uses Btrfs for local storage. The board enables ext4 to read the factory WLAN MAC from `persist`. [Production storage](production.md#storage-migration-and-recovery)
- Keep the native systemd and Docker container interfaces, cgroup v2 (with freezer and eBPF device filtering), namespaces, seccomp and local OverlayFS storage. Retain `nftables` (`inet`/`ipv4`/`ipv6`), `nft_compat` (`iptables-nft` xtables compatibility), `br_netfilter`, conntrack, NAT, `bridge`/`veth` and `TUN`. NFSv4.2 is available for optional NAS mounts after local boot. [systemd requirements](https://github.com/systemd/systemd/blob/main/README#requirements)
- Keep AF_ALG hash/skcipher, MD5 and DES/CBC for the iwd startup probes. Use the signed cfg80211 database. [iwd startup checks](https://kernel.googlesource.com/pub/scm/network/wireless/iwd/+/refs/heads/master/src/main.c)
- Keep Venus with Iris disabled for SM8250 Main 10 decode. The [upstream ADSP fix](../devices/alioth/patches/0006-arm64-dts-qcom-sm8250-make-adsp-remote-heap-no-map.patch) keeps Linux allocations out of the FastRPC heap after the DSP takes ownership. [Accelerator choices](../devices/alioth/acceleration.md)
- Keep Landlock, Yama, restricted unprivileged kernel logs and BPF, strict mappings, randomization and stack protection. Hardened Usercopy is compiled in with checks off by default until enabled on the kernel command line. ARM32 compatibility, Binder and unused mobile peripherals stay out of the profiles.

### C dialect and diagnostics

Kernel code follows Kbuild's GNU C11 mode. Kbuild treats implicit types, undeclared function calls and non-prototype function declarations as errors. The PM8150B target also rejects missing prior prototypes, GNU designators and unknown warning options. New standalone userspace C tools should select C23 in their own build targets. [Driver build flags](../devices/alioth/patches/0002-power-supply-add-pm8150b-telemetry.patch#L57)

CI sets `KBUILD_EXTRA_WARN=e` for both profiles so compiler, assembler and linker warnings fail the build. To reproduce this locally, prefix either build command with `KBUILD_EXTRA_WARN=e`, for example `KBUILD_EXTRA_WARN=e ./scripts/build-kernel alioth bringup`.

## Build checks

The builder manages a shared patched worktree in `out/alioth/<tag>/linux/`. Make persistent changes in the [shared fragments](../config/kernel/) or [device inputs](../devices/alioth/).

1. Upstream `merge_config.sh -n -s` applies the selected fragments with unknown-symbol warnings and Kconfig errors enabled. Kconfig resolves dependencies with `allnoconfig`. The builder checks the resulting `.config` against the common and [profile-specific built-ins](../devices/alioth/boot.conf). Production requires built-in Btrfs for root and ext4 for `persist`.
2. The [DTB validator](../scripts/check-kernel-dtb) checks required schemas, diagnostics, root compatibles, overlapping memory reservations and [board properties](../devices/alioth/config/dtb-requirements.toml). Each TOML table names an enabled node by absolute path. Values specify a string or an array of 32-bit cells.
3. The builder and boot packers check that both the raw `Image` and `Image.gz-dtb` fit within `BOOT_RAMDISK_OFFSET - BOOT_KERNEL_OFFSET`. The [first boot record](../devices/alioth/research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) documents the overlap and reserved GPIO failures.
4. The builder checks both module dependency indices before publishing the staged module tree.

## Build artifacts

Each profile writes to `out/alioth/<tag>/<profile>/`.

| Path | Contents |
| --- | --- |
| `kbuild/arch/arm64/boot/` | `Image` and the board DTB under `dts/<KERNEL_DTB>` |
| `kbuild/` | Effective `.config`, `vmlinux`, `System.map` and the release in `include/config/kernel.release` |
| `modules/lib/modules/<kernelrelease>/` | Staged modules and `depmod` indices |
| `build.log`, `processed-schema.json` | Build output and processed DT schema database |

The build entry point removes the profile's `kernel-build.state` before rebuilding and publishes a new record after Kbuild, module installation, input verification and a final managed source check succeed. The record tracks the pinned commit and the local file state of source inputs and artifacts. A failed rebuild leaves the profile ineligible for packing.

The boot and rootfs packers take the same release lock as the kernel builder and verify `kernel-build.state` before assembly and again before publication. Rebuild the affected profile if its inputs or outputs have changed.
