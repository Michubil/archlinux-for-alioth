# Redmi K40 board support

The kernel build applies the [board patches](../kernel/patches/) against the [pinned Linux Stable release](../alioth.conf) and validates the resulting device tree against [DTB requirements](../kernel/dtb-requirements.toml). [0009](../kernel/patches/0009-arm64-dts-qcom-add-xiaomi-redmi-k40-alioth.patch) adds the Alioth DTS together with its Makefile entry, so the series applies to the unmodified release.

## Local kernel patches

The [Linux 7.4 review](research/sources.md#linux-74-on-alioth) tracks upstream support for Alioth. Keep local changes for missing board support or a failure demonstrated on Alioth. Recheck these gaps when changing the kernel pin. Patch files are named after their `Subject:` lines in lowercase, following `git format-patch`.

| Patch | Board requirement |
| --- | --- |
| [0001](../kernel/patches/0001-dt-bindings-arm-qcom-add-xiaomi-alioth.patch) | Describe the Alioth compatible with its SM8250 fallback. |
| [0002](../kernel/patches/0002-dt-bindings-power-supply-add-qualcomm-pm8150b.patch) | Describe the PM8150B charger and Gen4 fuel gauge. |
| [0003](../kernel/patches/0003-power-supply-report-pm8150b-charger-and-fuel-gauge-telemetry.patch) | Read charger and fuel gauge data without changing firmware settings. |
| [0004](../kernel/patches/0004-rtc-pm8xxx-keep-the-alioth-epoch-correction-in-memory.patch) | Apply a [volatile UTC offset](system.md#offline-clock-recovery) while preserving the shared PM8150 counter. |
| [0005](../kernel/patches/0005-nvmem-qcom-spmi-sdam-match-nvmem-size-to-raw-register-offsets.patch) | Expose the full SDAM register window for cells such as `fg-history@80`. |
| [0006](../kernel/patches/0006-dt-bindings-power-supply-pm8150b-describe-battery-history.patch) | Describe the monitored battery and firmware history cell. |
| [0007](../kernel/patches/0007-power-supply-pm8150b-report-battery-health-and-history.patch) | Report [battery health and firmware history](server-hardware.md#power-supply-interfaces). |
| [0008](../kernel/patches/0008-power-supply-pm8150b-report-the-settled-usb-current-limit.patch) | Report the settled SMB5 input limit independently of the configured limit and TCPM contract. |
| [0009](../kernel/patches/0009-arm64-dts-qcom-add-xiaomi-redmi-k40-alioth.patch) | Add the Alioth DTS and register its DTB target in the Qualcomm Makefile. |

## Board integration

| Area | Board configuration and observations |
| --- | --- |
| Boot and memory | ABL uses the board and SoC IDs to select the tree, then supplies live RAM banks and fixups. The framebuffer exposes one 1080×2400 frame from the stock 35 MiB splash region. A separate Ramoops reservation holds restart diagnostics. [Target capture](research/target-unit.md) · [Community sources](research/sources.md#community-ports) |
| CPU and interconnects | Adds the Snapdragon 870 prime-core OPP (3.1872 GHz) and inherits all eight CPU interconnect paths and vote tags from SM8250. |
| TLMM | The target hung during `sm8250-pinctrl` probe with the reservation property missing. Setting `gpio-reserved-ranges = <28 4>, <40 4>` on `&tlmm` resolved the hang. [Boot record](research/target-unit.md#boot-and-recovery) |
| UFS | PM8150 L17/L6/S4 (with `regulator-allow-set-load` and LPM/HPM modes) supply the controller and L5/L9 supply the QMP PHY. Upstream `ufshcd-qcom` probes `WDC SDINFDK4-128G` and all six LUNs (`sda`–`sdf`) without vendor private timing. |
| USB | DWC3 runs as a high-speed USB 2.0 peripheral with sink-only PM8150B Type-C. The [installed system](system.md#first-boot-and-services) provides NCM independently of Wi-Fi. |
| Power and keys | PM8150 GPIO6 is Volume Up. PON serves power, Volume Down, bootloader (`0x2`) and recovery (`0x1`) modes. `qcom_wdt` exposes `/dev/watchdog0`. UFS, USB and Wi-Fi share PMIC rails. [Server hardware](server-hardware.md) |

Linux uses the resident SCM/PSCI, AOP/RPMh, command DB and SMEM services. The WLAN and accelerator firmware inputs are listed separately. [WLAN](server-hardware.md#firmware-input) · [Accelerators](acceleration.md#firmware-staging) · [Kernel configuration](kernel-build.md#kernel-configuration)

[Acceptance criteria](testing.md#device-acceptance)
