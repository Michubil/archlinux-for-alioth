# Alioth verification for Phases 1 through 3.2

| Phase | Verified against existing evidence |
| --- | --- |
| 1 and 2.1 · Stock board and DTS | DTBO entry 7 supplies `<44 0>` and Kona v2.1 supplies `<356 0x20001>`. Both built DTBs are identical, match the checked stock reservations and have 23 fixed non-overlapping intervals. The 1 MiB Ramoops node has `no-map`. The current PON node omits the `mode-normal` property flagged by the earlier schema log. [Stock evidence](../devices/alioth/research/vendor.md) · [Board implementation](../devices/alioth/README.md) |
| 2.2 · Server hardware | Both images link the read-only PM8150B driver. The checked register offsets and sample conversions agree with MiCode. All three WLAN manifest files are present and select the China K11A BDF. [Server hardware](../devices/alioth/server-hardware.md) |
| 2.3 · Accelerators | All 41 firmware inputs are present. ZAP is integrated. Venus, ADSP and CDSP have 10, 17 and 8 matching load files and fit their compiled carveouts. The modules and dependency sets exist. [Accelerator staging](../devices/alioth/acceleration.md#firmware-staging) |
| 3.1 · Kconfig | The profiles retain 316 bring-up and 306 production fragment requests. Their 13 effective differences are diagnostic or gadget serial-console selections. Both retain built-in UFS, Btrfs, QCA6390 and the HPD helper. [Profiles](../devices/alioth/kernel-config.md) |
| 3.2 · Cross-build | Both builds use the pinned `v7.3.7` source and project patches. Each has one Alioth DTB and 44 AArch64 modules with matching Kbuild order, release in `vermagic` and complete dependency indices. [Build record](stage-3.2-kernel-build.md) |

## Findings to retain before production

- **Hardened Usercopy.** Both recorded configs include the code with default checks off. There is no override in the candidate command line. Set and verify the intended policy for production. [Security selection](../config/kernel/security.config#L8) · [Boot default](../sources/linux/mm/usercopy.c#L265)
- **SMB5 telemetry.** The local driver maps raw termination to `Full` and derives status from the USB power path. Stock reporting also considers pack health, capacity and charge-path policy. Use separate voltage, current, temperature and supply readings for server decisions. [Local status](../devices/alioth/patches/0002-power-supply-add-pm8150b-telemetry.patch#L216) · [Stock status](../sources/reference/micode-linux/drivers/power/supply/qcom/smb5-lib.c#L2689)
- **DSP processing.** FastRPC supports unsigned process domains on CDSP. ADSP requires the appropriate signed domain. Verify execution on the required domain after its device appears. [FastRPC registration](../sources/linux/drivers/misc/fastrpc.c#L2596)

Unit-specific ABL, UFS, Wi-Fi calibration, charging and thermal policy, and accelerator firmware and throughput are covered by the [hardware checks](review-grok-project.md#production-and-hardware).
