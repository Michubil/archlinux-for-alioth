# Redmi K40 hardware and Linux coverage

The sole target is the China `M2012K11AC` with Snapdragon 870 (SM8250 v2.1), 8 GB LPDDR5, 128 GB UFS (`WDC SDINFDK4-128G`), QCA6390 WLAN (`17cb:1101` / `17cb:0108`), a 4520 mAh battery and `OS1.0.3.0.TKHCNXM` firmware. The [slot B retest](target-unit.md#slot-b-retest-on-linux-738) covers RAM boot, USB and warm-reset recovery. Run remaining P0 stability checks and P1 workloads on the installed Arch Linux ARM system.

[Board support](../README.md) · [Target unit capture](target-unit.md) · [Acceptance criteria](../../../docs/testing.md#device-acceptance) · [Stock evidence](vendor.md) · [Source revisions](sources.md)

## P0 boot, stability and recovery

### Core platform and storage

| Hardware | Linux support and observations |
| --- | --- |
| CPU and interrupts | Four Cortex-A55 and four Cortex-A77 CPUs in 4+3+1 domains. The [board DTS](../dts/sm8250-xiaomi-alioth.dts) adds `cpu7_opp22` at 3.1872 GHz. The [production measurements](target-unit.md#cpu-and-thermal-measurements) showed CPU7 at a median 3.1872 GHz under single-core load and 2.8416 GHz under all-core load. The upstream SoC DTSI supplies PSCI/SMCCC, GICv3, the architectural timer and Qualcomm PDC. |
| RAM and firmware | ABL establishes live DRAM banks (`80894000`–`27fffffff`), SMEM and RPMh command DB. The mainline layout includes 22 reservations matching the captured Android FDT plus a 1 MiB Ramoops region at `0xb0000000`. The reserved range was observed in `/proc/iomem`. |
| UFS `1d84000` | `SCSI_UFS_QCOM` and QMP UFS PHY probe `WDC SDINFDK4-128G` (`rev=1270`, 6 LUNs, 4096-byte logical blocks) cleanly using upstream timing and PM8150 L17/L6/S4/L5/L9 rails. |
| SoC power and I/O | RPMh/GCC, AOSS reset, refgen regulator, SM8250 interconnect, EPSS, SPMI PMIC arbiter, apps/Adreno SMMUs, and TLMM (`gpio-reserved-ranges = <28 4>, <40 4>`). |

### Power and thermal management

| Hardware | Linux support and observations |
| --- | --- |
| PM8150B SMB5 and Gen4 | Local `qcom-pm8150b-power` driver exposes read-only `pm8150b-usb` and `pm8150b-battery` telemetry on the 4520 mAh pack. |
| Board temperature | SM8250 TSENS, PMIC die sensors and five populated ADC5 board thermistors (`cpu_board`, `quiet_board`, `usb_connector`, `charger_board`, `wifi_board` on `0x52` + GPIO5 Hi-Z). Unpopulated PM8150 `0x4c` (`xo_therm`) is omitted. [Power integration](../server-hardware.md#thermal-power-management-and-recovery) |

### USB and recovery

| Hardware | Linux support and observations |
| --- | --- |
| USB-C | DWC3 high-speed on UTMI, SNPS USB2 PHY and PM8150B TCPM support ConfigFS NCM (`192.168.77.2/30`) in both profiles. Bring-up adds ACM (`/dev/ttyACM0`). |
| Recovery and diagnostics | The APSS watchdog registered `/dev/watchdog0`, and `simpledrm` provided the `tty0` console. The board configures PSCI, PMIC PON (`mode-bootloader` / `mode-recovery`), PM8941 power/resin keys, PM8150 GPIO6 Volume Up and pstore. [Warm reboot](target-unit.md#slot-b-retest-on-linux-738) preserved the previous console and kernel log. Watchdog reset remains pending. |

## P1 Wi-Fi

QCA6390 PCIe trained at Gen2 x1. The [WLAN manifest](../firmware/qca6390-k11a.files) stages `amss.bin`, `m3.bin` and `bd_k11a.elf` renamed to `board.bin`. On the first boot, `ath11k_pci` registered `wlan0` with an all-zero MAC. The [production system](target-unit.md#wi-fi-station-discovery) applied the factory MAC, scanned both bands and reconnected automatically on 5 GHz 802.11ax after a radio power cycle. Confirm the driver's board file selection at boot.

## P1 accelerators and media interfaces

| Hardware | Selected Linux path |
| --- | --- |
| Adreno 650 and GMU | MSM DRM, SM8250 GPUCC, Adreno SMMU and QFPROM speed bins. Use upstream SQE and GMU with the signed Alioth ZAP and native Mesa Freedreno/Turnip. |
| VPU `0xaa00000` | `qcom,sm8250-venus`, SM8250 VideoCC and V4L2 mem2mem. Venus is selected for Main 10 decode on this tag. |
| Hexagon | PAS remoteproc, SMEM GLINK, FastRPC and separate MDT firmware. ADSP and CDSP are in scope. SLPI stays disabled. |

[Selected interfaces and firmware](../acceleration.md) · [Workload results](target-unit.md#p1-workloads-on-linux-738)

## Out-of-scope peripherals

- Display (`1080x2400` panel, used only via ABL `simple-framebuffer` in `bringup`), touch, QCA6390 Bluetooth (shares WLAN PMU), camera/CCI, PM8150L flash, fingerprint (`Truly/fpc`), NFC, external SDX55 cellular modem, audio/CS35L41, haptics, IR and accessory sensors remain outside the server scope while retaining shared dependencies and reserved memory.
