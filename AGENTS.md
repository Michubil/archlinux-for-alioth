# Arch Linux ARM on Redmi K40 (`alioth`)

## Scope

- Develop only for Alioth on the x86_64 laptop. Add tools and directories only as needed for Alioth.
- Run official Arch Linux ARM natively on AArch64. Exclude Android kernels and containers, compatibility layers, chroot and proot from the target runtime. Native Linux services may use Docker.
- Use Wi-Fi as the primary production network. Keep startup and core services independent of NAS.

## Hardware access

- Direct and NAS-mediated phone access requires explicit authorization. Limit each hardware phase to the approved operations (read-only inspection, boot tests, reboots, flashing or partition changes).
- For bring-up, SSH to the NAS that hosts the phone over USB. Prioritize USB flashing, NCM SSH and ACM recovery. Validate Wi-Fi separately as a production feature.
- Bring up Linux in a RAM-resident initramfs. The installed ABL blocks `fastboot boot` while the active slot retains stock DTBO. Follow the [verified boot procedure](docs/bringup.md).
- Preserve Android slot A during bring-up. Before flashing slot B, confirm on the device that B is inactive and A is bootable and marked successful.
- Deploy to `userdata` only after acceptance of [P0 and P1 hardware](devices/alioth/research/hardware.md) and explicit authorization for [storage migration](docs/production.md).

## Kernel and build

- Use only official Linux Stable for kernel builds. Preserve the complete upstream tree in `sources/linux/`. Use vendor and community trees and mailing-list patches for research.
- Track the series, tag and lifecycle in [device.conf](devices/alioth/device.conf). `active` receives features, fixes and LTS migrations. `maintenance` stays on its final LTS with security and essential fixes. `eol` receives no maintenance.
- Check upstream drivers, SoC support, bindings and firmware first. Use standard bindings and minimal patches backed by hardware evidence. Preserve shared dependencies and unrelated upstream code. Drop superseded patches.
- Use the relevant [kernel skill](skills/README.md) for patch messages, regression attribution, stable backports and related defects.
- Build with `scripts/build-kernel alioth <profile>` (`bringup` or `production`) using AArch64 Kconfig, upstream Kbuild and Arch Clang/LLVM. The [kernel builder](docs/kernel-build.md) manages worktrees and artifacts under `out/`. Preserve local research evidence such as `out/alioth/<tag>/reference-stock/` during cleanup.

## Project layout

- Keep board Kconfig, DTS, patches, firmware manifests, overlays and tools in `devices/alioth/`. Shared Kconfig fragments belong in `config/kernel/`.
- Keep the device argument on build and check commands. Drive shared scripts and initramfs profiles from [boot.conf](devices/alioth/boot.conf), [rootfs.conf](devices/alioth/rootfs.conf) and the [board overlay](devices/alioth/overlay/). Both profiles use [devices.list](initramfs/devices.list).
- Keep portable service configuration in `rootfs/server/`. Preserve portability of data, network identity and domains. Prefer standard Linux, systemd, Kbuild and media interfaces.
- Keep the root README in Simplified Chinese.

## Verification

- Run tests, including smoke tests, only when explicitly requested. Establish provenance before using third-party executables or scripts.
- Distinguish upstream support, configured features, successful builds, driver initialization and runtime results. Record device observations in the [target-unit log](devices/alioth/research/target-unit.md) and flag pending [acceptance checks](docs/testing.md#device-acceptance).
- Verify GPU, VPU and DSP independently. Base format and acceleration claims on observed workloads.
