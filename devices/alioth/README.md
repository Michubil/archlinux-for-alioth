# Redmi K40 board support

The board DTS and device patches enable `xiaomi,alioth` on the [pinned Linux Stable release](device.conf). Both profiles share these inputs: [DTS](dts/sm8250-xiaomi-alioth.dts) · [DTS registration](patches/0001-arm64-dts-qcom-register-xiaomi-alioth.patch) · [PM8150B telemetry](patches/0002-power-supply-add-pm8150b-telemetry.patch) · [Type-C HPD helper](patches/0003-drm-bridge-select-kms-helper-for-aux-hpd.patch) · [Adreno GMU wake-up](patches/0004-drm-msm-a6xx-stop-gpu-wake-ups-losing-gmu-replies.patch) · [MSM VM fence timeout](patches/0005-drm-msm-bound-the-fence-wait-in-vm-close.patch) · [ADSP heap isolation](patches/0006-arm64-dts-qcom-sm8250-make-adsp-remote-heap-no-map.patch)

## Board integration

| Area | Board configuration and observations |
| --- | --- |
| Boot and memory | Select Alioth `<44 0>` and Kona v2.1 `<356 0x20001>`. ABL supplies the live RAM banks (`80894000`–`27fffffff`) and fixups. The 23 fixed reservations include the 35 MiB splash region at `0x9c000000` and `ramoops@b0000000` (`no-map`, 1 MiB, `max-reason = <5>`). Following [SteamOSforAlioth](research/sources.md#community-ports), `simple-framebuffer` exposes only the first 1080×2400 frame to the boot console. [Target capture](research/target-unit.md) |
| CPU and interconnects | Adds Snapdragon 870 `cpu7_opp22` (3.1872 GHz) and overrides `&cpu0`–`&cpu7` interconnect votes with `QCOM_ICC_TAG_ACTIVE_ONLY`. |
| TLMM | The target hung during `sm8250-pinctrl` probe with the reservation property missing. Setting `gpio-reserved-ranges = <28 4>, <40 4>` on `&tlmm` resolved the hang. [Boot record](research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) |
| UFS | PM8150 L17/L6/S4 (with `regulator-allow-set-load` and LPM/HPM modes) supply the controller and L5/L9 supply the QMP PHY. Upstream `ufshcd-qcom` probes `WDC SDINFDK4-128G` and all six LUNs (`sda`–`sdf`) without vendor private timing. |
| USB | Both profiles use upstream gadget-only DWC3 (`CONFIG_USB_DWC3_GADGET=y`, `dr_mode = "peripheral"`) with high-speed UTMI, PM8150 L5/L12/L2 PHY rails, and sink-only PM8150B Type-C (no source `vbus-supply`). Bring-up binds ConfigFS NCM (`192.168.77.2/30`) and ACM (`/dev/ttyACM0`). Production ships an independent `alioth-usb-ncm.service` fallback. [First-boot guide](../../docs/bringup.md) · [Production guide](../../docs/production.md) |
| Power and keys | PM8150 GPIO6 is Volume Up. PON serves power, Volume Down, bootloader (`0x2`) and recovery (`0x1`) modes. `qcom_wdt` exposes `/dev/watchdog0`. Retain shared PMIC rails across UFS, USB and Wi-Fi. [Server hardware](server-hardware.md) |

Linux uses the resident SCM/PSCI, AOP/RPMh, command DB and SMEM services. The WLAN and accelerator firmware inputs are listed separately. [WLAN](server-hardware.md#firmware-input) · [Accelerators](acceleration.md#firmware-staging) · [Kernel profiles](../../docs/kernel-build.md#kernel-profiles)

## Remaining hardware verification

1. Verify cold-start and delayed USB attachment, power removal and restoration, clean power-off and watchdog reset. [Normal restart on B](research/target-unit.md#normal-restart-after-confirmation)
2. Measure long-term temperatures and battery current on the intended production supply. [CPU and thermal measurements](research/target-unit.md#cpu-and-thermal-measurements)
3. Verify direct SSH after an IPv6 prefix change. [Wireless results](research/target-unit.md#wi-fi-station-discovery)
4. Follow up on Venus drain and clock faults, color processing and DSP application calls. [Workload results](research/target-unit.md#p1-workloads-on-linux-738) · [Acceptance sequence](../../docs/testing.md#device-acceptance)
