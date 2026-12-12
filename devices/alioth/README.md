# Redmi K40 board support

The board DTS and device patches enable `xiaomi,alioth` on official Linux Stable `v7.3.7`. Both profiles share these inputs: [DTS](dts/sm8250-xiaomi-alioth.dts) · [DTS registration](patches/0001-arm64-dts-qcom-register-xiaomi-alioth.patch) · [PM8150B telemetry](patches/0002-power-supply-add-pm8150b-telemetry.patch) · [Type-C HPD helper](patches/0003-drm-bridge-select-kms-helper-for-aux-hpd.patch) · [Adreno GMU wake-up](patches/0004-drm-msm-a6xx-stop-gpu-wake-ups-losing-gmu-replies.patch) · [MSM VM fence timeout](patches/0005-drm-msm-bound-the-fence-wait-in-vm-close.patch) · [DWC3 suspend guard](patches/0006-usb-dwc3-qcom-legacy-no-crash-in-suspend-without-a-host.patch)

## Board integration

| Area | Board configuration and observations |
| --- | --- |
| Boot and memory | Select Alioth `<44 0>` and Kona v2.1 `<356 0x20001>`. ABL supplies the live RAM banks (`80894000`–`27fffffff`) and fixups. Keep the 23 fixed reservations, including `simple-framebuffer` (`0x9c000000`, 1080×2400) for bring-up console and `ramoops@b0000000` (`no-map`, 1 MiB, `max-reason = <5>`). [Target capture](research/target-unit.md) |
| CPU and interconnects | Adds Snapdragon 870 `cpu7_opp22` (3.1872 GHz) and overrides `&cpu0`–`&cpu7` interconnect votes with `QCOM_ICC_TAG_ACTIVE_ONLY`. |
| TLMM | The target hung during `sm8250-pinctrl` probe with the reservation property missing. Setting `gpio-reserved-ranges = <28 4>, <40 4>` on `&tlmm` resolved the hang. [Boot record](research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) |
| UFS | PM8150 L17/L6/S4 (with `regulator-allow-set-load` and LPM/HPM modes) supply the controller and L5/L9 supply the QMP PHY. Upstream `ufshcd-qcom` probes `WDC SDINFDK4-128G` and all six LUNs (`sda`–`sdf`) without vendor private timing. |
| USB | DWC3 high-speed in `dr_mode = "peripheral"` on UTMI, PM8150 L5/L12/L2 PHY rails, and sink-only PM8150B Type-C (no source `vbus-supply`). Bring-up binds ConfigFS NCM (`192.168.77.2/30`) + ACM (`/dev/ttyACM0`); production ships an independent `alioth-usb-ncm.service` fallback. [First-boot guide](../../docs/bringup.md) · [Production guide](../../docs/production.md) |
| Power and keys | PM8150 GPIO6 is Volume Up. PON serves power, Volume Down, bootloader (`0x2`) and recovery (`0x1`) modes. `qcom_wdt` exposes `/dev/watchdog0`. Retain shared PMIC rails across UFS, USB and Wi-Fi. [Server hardware](server-hardware.md) |

Linux uses the resident SCM/PSCI, AOP/RPMh, command DB and SMEM services. The WLAN and accelerator firmware inputs are listed separately. [WLAN](server-hardware.md#firmware-input) · [Accelerators](acceleration.md#firmware-staging) · [Kernel profiles](../../docs/kernel-build.md#kernel-profiles)

## Remaining hardware verification

1. Verify `cpu7` reaches 3.1872 GHz (`cpu7_opp22`), verify `dr_mode = "peripheral"` VBUS attach, and verify `ramoops@b0000000` binding and warm-reset retention.
2. Verify read-only `persist` (`/dev/sda22`, `/wlan_mac.bin`) MAC provisioning and 5 GHz Wi-Fi association.
3. Validate GPU, VPU and DSP independently on hardware. [Target capture](research/target-unit.md#remaining-follow-ups)
