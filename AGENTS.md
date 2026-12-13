# Arch Linux ARM on Redmi K40 (`alioth`)

## Scope

- Develop only for Alioth on the x86_64 laptop. Add tools and directories only as needed for Alioth.
- Run official Arch Linux ARM natively on AArch64. Exclude Android kernels and containers, compatibility layers, chroot and proot from the target runtime. Native Linux services may use Docker.
- Use Wi-Fi as the primary production network. Keep startup and core services independent of NAS.

## Version control

- Use Jujutsu for changes in the colocated project root. Review `jj status`, `jj diff` and `jj log` before committing. Keep independent fixes separate with `jj split` or `jj commit` with explicit paths. Most jj commands snapshot new files, so keep private inputs and build outputs in ignored paths.
- For work on `main`, check the finished change after `jj commit` and advance the bookmark with `jj bookmark set main -r @-`. Review `jj git push --dry-run --remote origin --bookmark main` before an authorized push. Treat `main@origin` and its ancestors as published history.
- Use native Git for the independent Linux checkout in `sources/linux/`, its Kbuild worktree in `out/` and CI. Run project-level jj commands from the project root.

## Hardware access

- Direct and NAS-mediated phone access requires explicit authorization. Limit each hardware phase to the approved operations (read-only inspection, boot tests, reboots, flashing or partition changes).
- For bring-up, SSH to the NAS that hosts the phone over USB. Prioritize USB flashing, NCM SSH and ACM recovery. Validate Wi-Fi separately as a production feature.
- Bring up Linux in a RAM-resident initramfs. The installed ABL blocks `fastboot boot` while the active slot retains stock DTBO. Follow the [verified boot procedure](docs/bringup.md).
- Preserve Android slot A during bring-up. Before flashing slot B, confirm on the device that B is inactive and A is bootable and marked successful.
- Require [RAM boot, USB, UFS and recovery checks](docs/testing.md#before-storage-migration) and separate [storage migration authorization](docs/production.md#storage-migration-and-recovery) before overwriting shared `userdata`. Run remaining P0 stability checks and [P1 workloads](docs/testing.md#functional-hardware) after verifying local boot and USB SSH on the installed system.

## Kernel and build

- Use only official Linux Stable for kernel builds. Preserve the complete upstream tree in `sources/linux/`. Use vendor and community trees and mailing-list patches for research.
- Track the series, tag and lifecycle in [device.conf](devices/alioth/device.conf). `active` receives features, fixes and LTS migrations. `maintenance` stays on its final LTS with security and essential fixes. `eol` receives no maintenance.
- Check the pinned `KERNEL_TAG` for existing drivers, SoC data, bindings and firmware support. Before importing community code or changing kernel versions, compare the active driver path and both profiles against that tag. Reuse upstream facilities and drop redundant local overrides and patches. Keep hardware-specific changes minimal and evidence-based. Preserve shared dependencies and unrelated upstream code.
- Use the relevant [kernel skill](skills/README.md) for patch messages, regression attribution, stable backports and related defects.
- Build with `scripts/build-kernel alioth <profile>` (`bringup` or `production`) using AArch64 Kconfig, upstream Kbuild and Arch Clang/LLVM. The [kernel builder](docs/kernel-build.md) manages worktrees and artifacts under `out/`. Keep stock research inputs in `sources/reference/firmware/stock/` outside versioned build outputs.

## Project layout

- Keep board Kconfig, DTS, patches, firmware manifests, overlays and tools in `devices/alioth/`. Shared Kconfig fragments belong in `config/kernel/`.
- Keep the device argument on build and check commands. Drive shared scripts and initramfs profiles from [boot.conf](devices/alioth/boot.conf), [rootfs.conf](devices/alioth/rootfs.conf) and the [board overlay](devices/alioth/overlay/). Both profiles use [devices.list](initramfs/devices.list).
- Keep portable service configuration in `rootfs/server/`. Preserve portability of data, network identity and domains. Check existing scripts and services for functionality provided by Linux, Kbuild, systemd and Arch Linux ARM tools. Keep custom logic for device-specific behavior and recovery requirements.
- Keep the root README in Simplified Chinese.

## Verification

- Run tests, including smoke tests, only when explicitly requested. Establish provenance before using third-party executables or scripts.
- Distinguish upstream support, configured features, successful builds, driver initialization and runtime results. Record device observations in the [target-unit log](devices/alioth/research/target-unit.md) and flag pending [acceptance checks](docs/testing.md#device-acceptance).
- Verify GPU, VPU and DSP independently. Base format and acceleration claims on observed workloads.

## Enforced rules

| Rule | Enforcement |
| --- | --- |
| Use Python 3.14 for host scripts, tests and DT validation. | [check-project](scripts/check-project) runs Ruff with `py314` and the regression suite with `python3.14`. [CI](.github/workflows/ci.yml) uses the same command and creates the DT schema environment with Python 3.14. |
| Keep PID 1, consoles and the RAM profile's warm reset in `boot.conf`. Leave `root=` and the slot suffix to ABL. | Both packers and [check-project](scripts/check-project) use [boot_cmdline](scripts/lib/boot-args). [Regression tests](scripts/tests/test_boot_args.py) cover warm reset and ABL argument handling. |
| Give each installed file one owner. Keep fstab, iwd and the USB debug network in the board overlay. | [rootfs_files and check_server](scripts/check-image-inputs) validate the installation plan shared by [CI and the rootfs builder](scripts/lib/rootfs). |
| Preserve the existing ath11k station and ship A650 SQE compatible with the pinned driver. | [Board checks](devices/alioth/check-rootfs.py) read the staged iwd configuration and the installed firmware header. [Host tests](scripts/tests/test_rootfs.py) exercise the historical failures. |
| Confirm a production slot manually after [boot verification](docs/production.md#manual-slot-confirmation). Packaged callers must specify a read-only mode. | [check_slot_confirmation](scripts/check-image-inputs) checks overlay files and board tools. [Regression tests](scripts/tests/test_rootfs.py) replay the first-boot and systemd callers. The [slot tool](devices/alioth/tools/alioth-mark-slot-successful) requires an explicit mode. |
