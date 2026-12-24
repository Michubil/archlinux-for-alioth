# Redmi K40 board support

Both profiles build the [Alioth DTS](dts/sm8250-xiaomi-alioth.dts) and [board patches](patches/) against the [pinned Linux Stable release](device.conf). The [DTB requirements](config/dtb-requirements.toml) apply to both compiled device trees.

## Local kernel patches

The [Linux 7.4 review](research/sources.md#linux-74-on-alioth) covers both profiles. Keep local changes for missing board support or a failure demonstrated on Alioth. Recheck these gaps when changing the kernel pin.

| Patch | Board requirement |
| --- | --- |
| [0001](patches/0001-arm64-dts-qcom-register-xiaomi-alioth.patch) | Register the Alioth compatible and DTB target. |
| [0002](patches/0002-power-supply-add-pm8150b-telemetry.patch) | Read PM8150B SMB5 charger and Gen4 fuel gauge data without changing firmware charge settings. |
| [0007](patches/0007-rtc-pm8xxx-keep-alioth-epoch-in-memory.patch) | Apply a [volatile UTC offset](../../docs/production.md#offline-clock-recovery) while preserving the shared PM8150 counter. |
| [0011](patches/0011-power-supply-pm8150b-battery-monitoring.patch) | Extend 0002 with [battery monitoring](server-hardware.md#power-supply-interfaces) and read-only firmware history. See the [battery readings](research/target-unit.md#linux-740-production-boot). |
| [0012](patches/0012-nvmem-qcom-spmi-sdam-match-register-offset-window.patch) | Register the full SPMI peripheral offset window in `qcom-spmi-sdam` so Linux 7.4 `nvmem` range checks do not reject valid SDAM cells above `sdam->size`. |

## Board integration

| Area | Board configuration and observations |
| --- | --- |
| Boot and memory | ABL uses the board and SoC IDs to select the tree, then supplies live RAM banks and fixups. The framebuffer exposes one 1080×2400 frame from the stock 35 MiB splash region. A separate Ramoops reservation holds restart diagnostics. [Target capture](research/target-unit.md) · [Community sources](research/sources.md#community-ports) |
| CPU and interconnects | Adds the Snapdragon 870 prime-core OPP (3.1872 GHz) and inherits all eight CPU interconnect paths and vote tags from SM8250. |
| TLMM | The target hung during `sm8250-pinctrl` probe with the reservation property missing. Setting `gpio-reserved-ranges = <28 4>, <40 4>` on `&tlmm` resolved the hang. [Boot record](research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) |
| UFS | PM8150 L17/L6/S4 (with `regulator-allow-set-load` and LPM/HPM modes) supply the controller and L5/L9 supply the QMP PHY. Upstream `ufshcd-qcom` probes `WDC SDINFDK4-128G` and all six LUNs (`sda`–`sdf`) without vendor private timing. |
| USB | DWC3 runs as a high-speed USB 2.0 peripheral with sink-only PM8150B Type-C. [RAM bring-up](../../docs/bringup.md) exposes NCM and ACM. The [installed system](../../docs/production.md#first-boot-and-services) provides NCM independently of Wi-Fi. |
| Power and keys | PM8150 GPIO6 is Volume Up. PON serves power, Volume Down, bootloader (`0x2`) and recovery (`0x1`) modes. `qcom_wdt` exposes `/dev/watchdog0`. UFS, USB and Wi-Fi share PMIC rails. [Server hardware](server-hardware.md) |

Linux uses the resident SCM/PSCI, AOP/RPMh, command DB and SMEM services. The WLAN and accelerator firmware inputs are listed separately. [WLAN](server-hardware.md#firmware-input) · [Accelerators](acceleration.md#firmware-staging) · [Kernel profiles](../../docs/kernel-build.md#kernel-profiles)

[Pending handset checks](research/target-unit.md#remaining-follow-ups) · [Acceptance criteria](../../docs/testing.md#device-acceptance)
