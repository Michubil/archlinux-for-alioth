# Redmi K40 board support

The board DTS and registration patch enable `xiaomi,alioth` on official Linux Stable. Both profiles share these inputs and the PM8150B telemetry patch. [DTS](dts/sm8250-xiaomi-alioth.dts) · [Registration patch](patches/0001-arm64-dts-qcom-register-xiaomi-alioth.patch) · [Power patch](patches/0002-power-supply-add-pm8150b-telemetry.patch)

## Board integration

| Area | Board decision |
| --- | --- |
| Boot and memory | Select Alioth `<44 0>` and Kona v2.1 `<356 0x20001>`. The installed ABL supplies RAM banks and fixups. Keep the stock fixed reservations and inherited secure regions. Ramoops uses the live-stock 1 MiB interval at `0xb0000000` with `no-map`, a 512 KiB console and two 256 KiB crash records. [Stock evidence](research/vendor.md#reserved-memory-in-the-vendor-source) |
| UFS | Use PM8150 L17/L6/S4 for the controller and L5/L9 for the QMP PHY. Use upstream resets and link negotiation. Revisit MiCode's dedicated pad sequence or private HS-G4 timing only if cold probe or recovery evidence requires it. [Vendor wiring](research/vendor.md#board-wiring) |
| USB | Use DWC3 high-speed on UTMI, PM8150 L5/L12/L2 PHY rails and the PM8150B Type-C device/sink path at default USB power. The RAM initramfs binds ACM and NCM. [First-boot guide](../../docs/stage-3.3-first-boot.md) |
| Power and keys | PM8150 GPIO6 is Volume Up. PON serves power, Volume Down, bootloader and recovery modes. Normal reset uses PSCI. Retain shared PMIC rails across UFS, USB and Wi-Fi. [Server hardware](server-hardware.md) |

Linux uses the resident SCM/PSCI, AOP/RPMh, command DB and SMEM services. The WLAN and accelerator firmware inputs are listed separately. [WLAN](server-hardware.md#firmware-input-for-the-first-k40-image) · [Accelerators](acceleration.md#firmware-staging) · [Kernel build](../../README.md#build-an-alioth-kernel)

## Hardware checks for the first authorized boot phase

Confirm the ABL, effective DTB, RAM banks and Ramoops retention. Record CPU topology, regulator probes, IOMMU faults and the UFS part, negotiated gear and cold recovery. Check USB enumeration and reattach, PON keys, shutdown and warm restart. Stock GENI SE2 is disabled and the community UART patch selects SE12. Confirm connector pins and voltage before selecting UART output.
