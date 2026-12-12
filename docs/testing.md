# Alioth testing

## Continuous integration

[Alioth CI](../.github/workflows/ci.yml) runs static checks on every pull request, push to `main` and manual dispatch. The workflow selects kernel builds from the change set and runs them after static checks pass.

| Trigger or change | Kernel builds |
| --- | --- |
| Shared or device Kconfig fragments, `device.conf`, `boot.conf`, `dtb-requirements.toml`, DTS, patches, kernel builder, DTB validator, build-state library or CI workflow | `bringup` and `production` in parallel |
| Manual dispatch or unavailable comparison history | Both profiles |
| Push or pull request with a known base and changes limited to documentation, SSH client settings, userspace, firmware manifests or packaging scripts | Skipped |

`Alioth quality gate` reports the combined result. It requires successful static checks and either a successful kernel matrix or an explicit decision to skip it. Use this check for a branch rule that requires CI before merging.

Each profile verifies the Linux Stable commit after fetching or restoring the bare repository. Only `production` saves the shared source cache. Each successful profile can save its own ccache on a cache miss. The run summary shows the toolchain, source revision, DTB checks, payload sizes, build time and cache statistics. On failure, download `alioth-<profile>-diagnostics` for the available logs and resolved `.config`.

## Local host checks

Run the [static checks](../scripts/check-project) from the repository root on Arch Linux.

```bash
sudo pacman -S --needed actionlint python ruff shellcheck systemd
./scripts/check-project alioth
```

- Actionlint checks workflows. ShellCheck reports failures at `info` and above, including sourced libraries in the context of their callers. Ruff checks Python syntax, imports, common bug patterns and return paths. Host entry points under `scripts/` must be executable.
- The checker verifies device metadata, boot arguments, required initramfs inputs and the shared [device list](../initramfs/devices.list). Firmware manifests require two relative paths per line, LF endings and unique destinations across both manifests and the signed regulatory database.
- The checker validates the headless production console, 4 KiB sector setting, four Btrfs mounts, INI syntax and USB address agreement between profiles. It checks that the overlay supplies the marker required by the first-boot unit, stages board units and tools in a temporary root, enables the services listed in [rootfs.conf](../devices/alioth/rootfs.conf) and runs `systemd-analyze verify`.

### Kernel and image checks

- **Kernel builds** enforce the [profile-specific built-ins, board properties and kernel size limits](kernel-build.md#build-checks).
- **Full image validation** runs locally with [stock firmware and packaging tools](../README.md#镜像共用依赖). The [shared boot packer](../scripts/lib/boot-image) checks the ELF architecture, static BusyBox linkage, image size and alignment, then compares the unpacked kernel and ramdisk with the originals for both [bring-up](bringup.md) and [production](production.md).

## Device acceptance

Limit direct and NAS-mediated device work to explicitly authorized operations. Confirm slot B is inactive and Android slot A is bootable and marked successful before flashing B. Record the image, hardware observations and outstanding checks in the [target-unit log](../devices/alioth/research/target-unit.md). [Boot procedure](bringup.md#deploying-to-inactive-slot-b)

### Before storage migration

Keep Android's `userdata` intact throughout [P0 and P1](../devices/alioth/research/hardware.md). Use the [first mainline boot record](../devices/alioth/research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) as the baseline for device observations.

The [bring-up packer](../scripts/build-boot-image) supplies BusyBox and Dropbear for P0 over USB. Run these checks with the phone disconnected from Wi-Fi. P1 workload checks still need wireless authentication tools, matching kernel modules and dependencies, [accelerator firmware](../devices/alioth/acceleration.md#firmware-staging) and native AArch64 tools for Mesa, V4L2 and FastRPC in RAM.

| Scope | Acceptance evidence |
| --- | --- |
| P0 boot and access | From the laptop, SSH to the NAS and confirm USB access to the handset in the authorized flashing mode. After RAM boot, verify peripheral-only USB attach, [NCM SSH and the ACM console](bringup.md#connecting-over-usb). Confirm access returns after an authorized reboot. |
| P0 platform | Verify the updated CPU frequency ceiling under load and read-only UFS discovery. Check sustained temperatures, adapter removal and restoration, clean shutdown, watchdog reset and Ramoops retention across a warm reboot. |
| P1 Wi-Fi | Confirm the selected K11A board file. [Apply the factory MAC in RAM](bringup.md#factory-wi-fi-address-in-ram) and verify the live address, 5 GHz association, traffic and reconnect. Test production first-boot automation separately. |
| P1 GPU | Confirm hardware rendering on Adreno 650 with a native Mesa workload and check runtime power management and SMMU faults. |
| P1 VPU | Record exposed Venus formats and actual decode and encode results, including 4K HEVC Main 10 decode and NV12 encoder input. Verify buffer exchange and HDR conversion before claiming the combined path. |
| P1 DSP | For ADSP and CDSP separately, verify firmware startup, GLINK, FastRPC device creation, native calls on the required domains and restart behavior. |

Use the [accelerator checks](../devices/alioth/acceleration.md#first-hardware-checks) for workload details. P0/P1 acceptance and explicit [storage migration authorization](production.md#storage-migration-and-recovery) are both required before writing `userdata`.

### After authorized migration

1. Verify local Btrfs boot, `switch_root`, systemd startup and first-boot expansion. Check the generated MAC configuration and the live interface address across boots.
2. Verify Wi-Fi, DNS, time sync, SSH and Docker without NAS. Exercise optional NAS mounts separately and confirm emergency USB NCM access with Wi-Fi unavailable.
3. Compare the running `androidboot.slot_suffix` with both GPT copies and check slot confirmation independently of service health. During authorized recovery exercises, record watchdog resets, bootloader retry counts, the actual fallback target and whether it can recover the production filesystem.
