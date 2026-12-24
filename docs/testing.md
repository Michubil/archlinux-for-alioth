# Alioth testing

## Continuous integration

Use the [Alioth quality gate](../.github/workflows/ci.yml) for branch protection. For kernel failures, download `alioth-<profile>-diagnostics` for the available logs and resolved `.config`.

## Local host checks

Run the [static checks and regression tests](../scripts/check-project) from the repository root on Arch Linux with Python 3.14.

```bash
sudo pacman -S --needed actionlint lychee python ruff shellcheck systemd
./scripts/check-project alioth
```

Host regressions use sample firmware in a temporary root. [Kernel validation](kernel-build.md#build-checks) uses the compiled outputs. Full images require [local firmware and packaging tools](kernel-build.md#boot-image-prerequisites). Driver initialization and workload results require device evidence.

## Device acceptance

Obtain explicit authorization for each phase, including reads through a USB host. The [inactive slot B procedure](bringup.md#deploying-to-inactive-slot-b) applies before storage migration. For an installed system, follow [production slot updates](production.md#boot-slot-updates). Record the running release, slot and hardware observations in the [target-unit log](../devices/alioth/research/target-unit.md).

### Before storage migration

Run the following checks from the RAM image over USB with Wi-Fi disconnected and Android's `userdata` intact. The [slot B retest](../devices/alioth/research/target-unit.md#slot-b-retest-on-linux-738) records the completed boot and warm restart checks.

| Scope | Acceptance evidence |
| --- | --- |
| P0 boot and access | Connect a USB host and verify that it detects the handset in the authorized flashing mode. After RAM boot, verify peripheral-only USB attach, [NCM SSH and the ACM console](bringup.md#connecting-over-usb). Confirm access returns after an authorized reboot. |
| P0 platform | Verify read-only UFS discovery, target partition labels and sizes, and Ramoops retention across a warm restart. |
| P0 recovery | Confirm [manual Fastboot access](bringup.md#recovery) and detection by the USB host. While Android still owns `userdata`, verify the return to a successful A slot. |

Complete these checks and obtain explicit [storage migration authorization](production.md#storage-migration-and-recovery) before writing `userdata`.

### After authorized migration

1. Verify `switch_root` to local Btrfs and systemd as PID 1. Check the mounted subvolumes, root writability, `systemd-growfs-root.service` and the resulting filesystem size.
2. With Wi-Fi unavailable, log in over NCM using the provisioned SSH key. Verify bidirectional traffic, a delayed USB connection and a local write.
3. Compare `androidboot.slot_suffix` with the intended slot and both GPT copies. Review the read-only dry run, obtain GPT write authorization and [confirm the slot manually](production.md#manual-slot-confirmation) before the next restart.
4. After an authorized restart, verify USB login, the persistent write and the confirmed slot's success flag in both GPT copies.

### P0 stability on the installed system

Verify CPU frequency under load, sustained temperatures, adapter removal and restoration, clean shutdown and watchdog reset. Check cold-start USB attachment and sustained traffic. During authorized recovery exercises, record bootloader success and retry values, the actual fallback target and whether it can access the production filesystem.

For the [7.4 driver changes](../devices/alioth/research/sources.md#linux-74-on-alioth), compare idle current and suspend behavior against 7.3.8 using the same supply and workload. Linux 7.4 inherits the SM8250 CPU interconnect defaults. Check that Type-C stays in sink and device roles on reconnect and that NCM SSH returns. If a dummy regulator warning appears, record the consumer, probe result and behavior of the affected device.

Compare read-only UFS direct reads at 128 KiB, 512 KiB and 1 MiB from the same offsets. Record the minimum frequency, link gear, throughput and changes in SCSI and Btrfs error counters. Verify runtime suspend and Hibern8 after the workload. [Frequency comparison](../devices/alioth/research/target-unit.md#ufs-active-frequency)

Record the supply's input current limit and battery current alongside temperatures. For full-duplex NCM, compare payload counts, interface drops at both ends and DWC3 IRQ thread CPU time during and after transfer. Check the effective IRQ affinity and measure both CPU0 and the CPU handling DWC3. [Production measurements and pending checks](../devices/alioth/research/target-unit.md#production-p0-on-linux-738)

### Functional hardware

Run P1 on the installed Arch Linux ARM system after local boot and USB management work. Use the matching kernel modules, [device firmware](../devices/alioth/acceleration.md#firmware-staging) and native workload tools.

| Scope | Acceptance evidence |
| --- | --- |
| P1 Wi-Fi | Verify QCA6390 enumeration behind the SM8250 PCIe root port at cold boot and after resume. Confirm K11A board selection and compare the generated MAC configuration with the live address across boots. Check station discovery and scanning through iwd. Verify 5 GHz association, traffic, reconnect, DNS, time sync and SSH with USB disconnected. |
| P1 GPU | Query GPU ID on the DRM render node to exercise firmware loading. Repeat a native Mesa workload across idle and wake cycles. Check render readback, process exit, GMU timeouts, SMMU faults and clean reboot. |
| P1 VPU | Identify Venus nodes by role. Verify 4K HEVC Main 10 decode, NV12 encoder input, output dimensions and drain to end-of-stream. Check SMMU, firmware and clock errors after each workload. Verify buffer exchange and HDR conversion before claiming the combined path. |
| P1 DSP | For ADSP and CDSP separately, verify firmware startup, GLINK, FastRPC device creation, native calls on the required domains and restart behavior. With ADSP FastRPC bound, confirm the 8 MiB heap is reserved outside CMA and check for stalls or external aborts under memory pressure and read-only UFS traffic. |

Record GPU, VPU and DSP results separately in the [target-unit log](../devices/alioth/research/target-unit.md). Check Docker with network storage unavailable. Exercise optional remote mounts separately.
