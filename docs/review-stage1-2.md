# Independent review of Phases 1 and 2

The 2026-12-05 review used Linux Stable `v7.3.7` at `c75c928bb4af01748aa107d9fb254e7ac79c49a9`, the board registration and PM8150B patches, the Alioth DTS, ALHP Clang/LLD 23.1.5 and dtschema 2026.9. It verified DTB and driver-object builds. [Independent build log](../out/review-stage1-2/build.log) · [Later profile and full-build verification](review-phases-1-to-3.2.md)

| Check | Recorded result |
| --- | --- |
| Patch and build | Both patches applied. The Alioth DTB and AArch64 `qcom-pm8150b-power.o` built successfully. |
| Device tree schema | The binding check and standalone `dt-validate` passed. The standalone diagnostics are authoritative because Kbuild's `CHECK_DTBS` ignores the validator exit status. |
| Reserved memory | The compiled DTB contained 23 fixed intervals with no overlap. Ramoops at `0xb0000000` kept its 1 MiB size and gained `no-map` to prevent stale cache data after a crash. The next stock display-dump interval starts at `0xb0400000`. |
| Patch style | Kconfig help and argument alignment were corrected. The local patches still draw `checkpatch --strict` notes for sign-off, binding split and MAINTAINERS. |

## Decisions and open hardware checks

- **Ramoops.** Keep the live-stock interval. The static OS1 merge omits the node. Warm-reset retention requires a device observation. [Stock reservations](../devices/alioth/research/vendor.md#reserved-memory-in-the-vendor-source)
- **Power.** Retain read-only telemetry and upstream RPMh selector rounding. The driver has no charge policy, SMB5 watchdog service or battery-temperature protection, and the Type-C profile disables PD. Keep the VBUS 0.5–3 A source table distinct from a sink charge limit. The fuel gauge reports linear raw SoC, which can differ from the stock UI's smoothing. [Power design](../devices/alioth/server-hardware.md)
- **Wi-Fi.** Preserve stock K11A `board.bin`. A matching generic `board-2.bin` entry can take priority. Verify PCI/QMI keys and the MAC source before provisioning. [Firmware selection](../devices/alioth/server-hardware.md#firmware-input-for-the-first-k40-image)
- **ADSP.** Keep the reusable 8 MiB upstream heap. Stock uses 12 MiB. Change the pool only when a measured workload establishes the need. [Acceleration](../devices/alioth/acceleration.md)
- **Firmware and media.** MDT program headers and split segment files fit their carveouts. PAS acceptance, 4K Main 10 decode, 8-bit encode, DMA-BUF sharing and tone mapping require hardware observations. [Firmware verification](review-phases-1-to-3.2.md)
