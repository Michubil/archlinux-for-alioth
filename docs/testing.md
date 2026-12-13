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
ruff check --isolated --no-cache --target-version py314 scripts/tests devices/alioth/check-rootfs.py
python3.14 -B -m unittest discover -s scripts/tests
```

- Actionlint checks workflows. ShellCheck reports failures at `info` and above, including sourced libraries in the context of their callers. Ruff checks Python syntax, imports, common bug patterns and return paths. Host entry points under `scripts/` must be executable.
- The checker verifies device metadata, boot arguments, required initramfs inputs and the shared [device list](../initramfs/devices.list). Firmware manifests require two relative paths per line, LF endings and unique destinations across both manifests and the signed regulatory database.
- The checker validates the 4 KiB sector setting, four Btrfs mounts with `x-systemd.growfs` on `/`, INI syntax and the address of `debug0` across profiles. It stages both overlays and the board tools in a temporary root through the [production installer](../scripts/lib/rootfs), enables the services listed in [rootfs.conf](../devices/alioth/rootfs.conf) and runs `systemd-analyze verify`.
- Both packers and CI use [boot_cmdline](../scripts/lib/boot-args) to check PID 1 and console order (`tty0` then `ttyGS0` for RAM, `ttynull` for production). The RAM profile requires `reboot=warm` for [Ramoops retention](../devices/alioth/research/target-unit.md#startup-and-recovery). Keep `--` out of the packaged line so Linux parses arguments appended by ABL. The production image passes the root partition via `alioth.rootdev`.
- [Alioth rootfs checks](../devices/alioth/check-rootfs.py) require `DefaultInterface=ath11k_pci` in the staged iwd configuration. The production builder reads the installed A650 SQE header and requires version `0x095` or newer. CI uses eight-byte header samples for the version comparison. Verify [station discovery](../devices/alioth/research/target-unit.md#wi-fi-station-discovery) and GPU initialization on the handset.
- [Rootfs regression tests](../scripts/tests/test_rootfs.py) stage the old first-boot and systemd slot callers as inert files. Both must fail the packaging check. [Manual slot confirmation](production.md#manual-slot-confirmation) requires separate on-device verification.

### Kernel and image checks

- **Kernel builds** enforce the [profile-specific built-ins, board properties and kernel size limits](kernel-build.md#build-checks).
- **Full image validation** runs locally with [stock firmware and packaging tools](../README.md#镜像共用依赖). The [shared boot packer](../scripts/lib/boot-image) checks the ELF architecture, static BusyBox linkage, image size and alignment, then compares the unpacked kernel and ramdisk with the originals for both [bring-up](bringup.md) and [production](production.md).

## Device acceptance

Limit direct and NAS-mediated device work to explicitly authorized operations. Confirm slot B is inactive and Android slot A is bootable and marked successful before flashing B. Record the image, hardware observations and outstanding checks in the [target-unit log](../devices/alioth/research/target-unit.md). [Boot procedure](bringup.md#deploying-to-inactive-slot-b)

### Before storage migration

Run the following checks from the RAM image over USB with Wi-Fi disconnected and Android's `userdata` intact. The [slot B retest](../devices/alioth/research/target-unit.md#slot-b-retest-on-linux-738) records the completed boot and warm restart checks.

| Scope | Acceptance evidence |
| --- | --- |
| P0 boot and access | From the laptop, SSH to the NAS and confirm USB access to the handset in the authorized flashing mode. After RAM boot, verify peripheral-only USB attach, [NCM SSH and the ACM console](bringup.md#connecting-over-usb). Confirm access returns after an authorized reboot. |
| P0 platform | Verify read-only UFS discovery, target partition labels and sizes, and Ramoops retention across a warm restart. |
| P0 recovery | Confirm [manual Fastboot access](bringup.md#recovery) and USB detection on the NAS. While Android still owns `userdata`, verify the return to a successful A slot. |

Complete these checks and obtain explicit [storage migration authorization](production.md#storage-migration-and-recovery) before writing `userdata`.

### After authorized migration

1. Verify `switch_root` to local Btrfs and systemd as PID 1. Check the mounted subvolumes, root writability, `systemd-growfs-root.service` and the resulting filesystem size.
2. With Wi-Fi unavailable, log in over NCM using the provisioned SSH key. Verify bidirectional traffic, a delayed USB connection and a local write.
3. Compare `androidboot.slot_suffix` with the intended slot and both GPT copies. Review the read-only dry run, obtain GPT write authorization and [confirm the slot manually](production.md#manual-slot-confirmation) before the next restart.
4. After an authorized restart, verify USB login, the persistent write and the confirmed slot's success flag in both GPT copies.

### P0 stability on the installed system

Verify CPU frequency under load, sustained temperatures, adapter removal and restoration, clean shutdown and watchdog reset. Check cold-start USB attachment and sustained traffic. During authorized recovery exercises, record bootloader success and retry values, the actual fallback target and whether it can access the production filesystem.

Compare read-only UFS direct reads at 128 KiB, 512 KiB and 1 MiB from the same offsets. Record the minimum frequency, link gear, throughput and changes in SCSI and Btrfs error counters. Verify runtime suspend and Hibern8 after the workload. [Frequency comparison](../devices/alioth/research/target-unit.md#ufs-active-frequency)

Record the supply's input current limit and battery current alongside temperatures. For full-duplex NCM, compare payload counts, interface drops at both ends and DWC3 IRQ thread CPU time during and after transfer. Check the effective IRQ affinity and measure both CPU0 and the CPU handling DWC3. [Production measurements and pending checks](../devices/alioth/research/target-unit.md#production-p0-on-linux-738)

### Functional hardware

Run P1 on the installed Arch Linux ARM system after local boot and USB management work. Use the matching kernel modules, [device firmware](../devices/alioth/acceleration.md#firmware-staging) and native workload tools.

| Scope | Acceptance evidence |
| --- | --- |
| P1 Wi-Fi | Confirm K11A board selection and compare the generated MAC configuration with the live address across boots. Check station discovery and scanning through iwd. Verify 5 GHz association, traffic, reconnect, DNS, time sync and SSH without the NAS. |
| P1 GPU | Query GPU ID on the DRM render node to exercise firmware loading. Confirm hardware rendering separately with a native Mesa workload and check runtime power management and SMMU faults. |
| P1 VPU | Identify Venus nodes by role. Verify 4K HEVC Main 10 decode, NV12 encoder input, output dimensions and drain to end-of-stream. Check SMMU, firmware and clock errors after each workload. Verify buffer exchange and HDR conversion before claiming the combined path. |
| P1 DSP | For ADSP and CDSP separately, verify firmware startup, GLINK, FastRPC device creation, native calls on the required domains and restart behavior. With ADSP FastRPC bound, confirm the 8 MiB heap is reserved outside CMA and check for stalls or external aborts under memory pressure and read-only UFS traffic. |

Record [accelerator results](../devices/alioth/acceleration.md#first-hardware-checks) separately for each device. Check Docker without the NAS and exercise optional NAS mounts separately.
