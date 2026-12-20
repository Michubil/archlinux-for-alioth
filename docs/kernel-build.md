# Alioth kernel build and configuration

## Host setup and build options

[Host setup](../README.md#构建内核) · [Build command](../scripts/build-kernel) · [Pinned release](../devices/alioth/device.conf)

For upgrades, fetch the official Linux Stable tag into `sources/linux/`. Set `JOBS` to limit parallelism or `CCACHE=1` to reuse compiler outputs. Reproduce CI diagnostics with `KBUILD_EXTRA_WARN=e ./scripts/build-kernel alioth bringup` or the corresponding production build.

## Kernel profiles

[Shared Kconfig](../config/kernel/) and [Alioth hardware](../devices/alioth/config/hardware.config) apply to both profiles. [Bring-up](../devices/alioth/config/bringup.config) adds panel and USB serial diagnostics for a RAM session. To load a module there, copy its dependencies from the matching build.

[Production](../devices/alioth/config/production.config) uses simplefb so the initramfs can [clear the boot logo](production.md#boot-display) with the virtual console disabled.

- Early WLAN initialization needs the [board firmware](../devices/alioth/server-hardware.md#firmware-input) in the initramfs. Reading the factory MAC from `persist` requires ext4 even with a Btrfs root.
- The [server fragment](../config/kernel/server.config) includes algorithms [iwd probes at startup](https://kernel.googlesource.com/pub/scm/network/wireless/iwd/+/refs/heads/master/src/main.c).
- The Type-C bridge needs a [KMS helper](../devices/alioth/patches/0003-drm-bridge-select-kms-helper-for-aux-hpd.patch) even on a headless system. The [ADSP fix](../devices/alioth/patches/0006-arm64-dts-qcom-sm8250-make-adsp-remote-heap-no-map.patch) protects the FastRPC heap after ownership transfers to the DSP. [Accelerator choices](../devices/alioth/acceleration.md)
- Hardened Usercopy checks default to off until enabled on the kernel command line. [Security settings](../config/kernel/security.config)

## Build checks

The shared tree at `out/alioth/<tag>/linux/` is generated. Make lasting changes in the [fragments](../config/kernel/) or [board inputs](../devices/alioth/).

For configuration failures, compare `kbuild/.config` with the [profile requirements](../devices/alioth/boot.conf). For device-tree failures, compare the compiled DTB with the [required properties](../devices/alioth/config/dtb-requirements.toml). The [first boot record](../devices/alioth/research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) explains the kernel size limit and GPIO reservations.

## Build artifacts

Each profile writes to `out/alioth/<tag>/<profile>/`.

| Path | Contents |
| --- | --- |
| `kbuild/arch/arm64/boot/` | `Image` and the board DTB under `dts/<KERNEL_DTB>` |
| `kbuild/` | Effective `.config`, `vmlinux`, `System.map` and the release in `include/config/kernel.release` |
| `modules/lib/modules/<kernelrelease>/` | Staged modules and `depmod` indices |
| `build.log`, `processed-schema.json` | Build output and processed DT schema database |

If a packer reports missing or stale `kernel-build.state`, rebuild that profile before packaging. A failed rebuild can leave older artifacts on disk.
