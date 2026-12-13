# Redmi K40 board support

Both profiles build the [Alioth DTS](dts/sm8250-xiaomi-alioth.dts) and [board patches](patches/) against the [pinned Linux Stable release](device.conf). The [DTB requirements](config/dtb-requirements.toml) apply to both compiled device trees.

## Board integration

| Area | Board configuration and observations |
| --- | --- |
| Boot and memory | ABL uses the board and SoC IDs to select the tree, then supplies live RAM banks and fixups. The framebuffer exposes one 1080×2400 frame from the stock 35 MiB splash region. A separate Ramoops reservation holds restart diagnostics. [Target capture](research/target-unit.md) · [Community sources](research/sources.md#community-ports) |
| CPU and interconnects | Adds Snapdragon 870 `cpu7_opp22` (3.1872 GHz) and overrides `&cpu0`–`&cpu7` interconnect votes with `QCOM_ICC_TAG_ACTIVE_ONLY`. |
| TLMM | The target hung during `sm8250-pinctrl` probe with the reservation property missing. Setting `gpio-reserved-ranges = <28 4>, <40 4>` on `&tlmm` resolved the hang. [Boot record](research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) |
| UFS | PM8150 L17/L6/S4 (with `regulator-allow-set-load` and LPM/HPM modes) supply the controller and L5/L9 supply the QMP PHY. Upstream `ufshcd-qcom` probes `WDC SDINFDK4-128G` and all six LUNs (`sda`–`sdf`) without vendor private timing. |
| USB | DWC3 runs as a high-speed USB 2.0 peripheral with sink-only PM8150B Type-C. [RAM bring-up](../../docs/bringup.md) exposes NCM and ACM. The [installed system](../../docs/production.md#first-boot-and-services) provides NCM independently of Wi-Fi. |
| Power and keys | PM8150 GPIO6 is Volume Up. PON serves power, Volume Down, bootloader (`0x2`) and recovery (`0x1`) modes. `qcom_wdt` exposes `/dev/watchdog0`. UFS, USB and Wi-Fi share PMIC rails. [Server hardware](server-hardware.md) |

Linux uses the resident SCM/PSCI, AOP/RPMh, command DB and SMEM services. The WLAN and accelerator firmware inputs are listed separately. [WLAN](server-hardware.md#firmware-input) · [Accelerators](acceleration.md#firmware-staging) · [Kernel profiles](../../docs/kernel-build.md#kernel-profiles)

[Pending handset checks](research/target-unit.md#remaining-follow-ups) · [Acceptance criteria](../../docs/testing.md#device-acceptance)
