# Redmi K40 board support

The board DTS and registration patch enable `xiaomi,alioth` on official Linux Stable. Both profiles share these inputs and the PM8150B telemetry patch. [DTS](dts/sm8250-xiaomi-alioth.dts) · [Registration patch](patches/0001-arm64-dts-qcom-register-xiaomi-alioth.patch) · [Power patch](patches/0002-power-supply-add-pm8150b-telemetry.patch)

## Board integration

| Area | Confirmed board configuration |
| --- | --- |
| Boot and memory | Select Alioth `<44 0>` and Kona v2.1 `<356 0x20001>`. ABL supplies the live RAM banks (`80894000`–`27fffffff`) and fixups. Keep the 23 fixed reservations, including `simple-framebuffer` (`0x9c000000`, 1080×2400) for bring-up console and `ramoops@b0000000` (`no-map`, 1 MiB). [Target capture](research/target-unit.md) |
| TLMM | Reserve `<28 4>` and `<40 4>` on `&tlmm`; omitting either causes an immediate TrustZone/XPU hang during `sm8250-pinctrl` probe. |
| UFS | PM8150 L17/L6/S4 (with `regulator-allow-set-load` and LPM/HPM modes) supply the controller and L5/L9 supply the QMP PHY. Upstream `ufshcd-qcom` probes `WDC SDINFDK4-128G` and all six LUNs (`sda`–`sdf`) without vendor private timing. |
| USB | DWC3 high-speed on UTMI, PM8150 L5/L12/L2 PHY rails and PM8150B Type-C sink/device path at default USB power. The bring-up initramfs binds ConfigFS NCM (`192.168.77.2/30`) and ACM (`/dev/ttyACM0`). [First-boot guide](../../docs/stage-3.3-first-boot.md) |
| Power and keys | PM8150 GPIO6 is Volume Up. PON serves power, Volume Down, bootloader (`0x2`) and recovery (`0x1`) modes. `qcom_wdt` exposes `/dev/watchdog0`. Retain shared PMIC rails across UFS, USB and Wi-Fi. [Server hardware](server-hardware.md) |

Linux uses the resident SCM/PSCI, AOP/RPMh, command DB and SMEM services. The WLAN and accelerator firmware inputs are listed separately. [WLAN](server-hardware.md#firmware-input) · [Accelerators](acceleration.md#firmware-staging) · [Kernel build](../../README.md#构建内核)

## Remaining hardware items

1. Add the Snapdragon 870 (`sm8250-ac`) 3.187 GHz OPP for `cpu7` (currently capped at 2.84 GHz with `Voltage update failed freq=3187200`).
2. Verify `ramoops@b0000000` binding and warm-reset retention, plus PON `reboot bootloader` from mainline.
3. Validate Wi-Fi 5 GHz association with provisioned MAC and validate GPU, VPU and DSP independently. [Target capture](research/target-unit.md#remaining-follow-ups)
