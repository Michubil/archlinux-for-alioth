# Redmi K40 hardware and Linux 7.3.7 coverage

The sole target unit is China `M2012K11AC` with Snapdragon 870 (SM8250 v2.1), 8 GB LPDDR5, 128 GB UFS (`WDC SDINFDK4-128G`), QCA6390 WLAN (`17cb:1101` / `17cb:0108`), 4520 mAh battery, and `OS1.0.3.0.TKHCNXM` firmware. All P0 subsystems booted on `7.3.7-alioth-bringup`. [Target unit capture](target-unit.md) · [Stock evidence](vendor.md) · [Source revisions](sources.md)

## P0 server and bring-up hardware

### Core platform and storage

| Hardware | Verified Linux path |
| --- | --- |
| CPU and interrupts | SM8250 models four Cortex-A55 and four Cortex-A77 CPUs in 4+3+1 frequency domains (`policy0` 1.80 GHz, `policy4` 2.42 GHz, `policy7` currently 2.84 GHz pending 3.187 GHz OPP). PSCI/SMCCC, GICv3, architectural timer and Qualcomm PDC work from upstream SoC DTSI. |
| RAM and firmware | ABL establishes live DRAM banks (`80894000`–`27fffffff`), SMEM and RPMh command DB. Linux keeps 23 fixed carveouts matching `/proc/iomem`. |
| UFS `1d84000` | `SCSI_UFS_QCOM` and QMP UFS PHY probe `WDC SDINFDK4-128G` (`rev=1270`, 6 LUNs, 4096-byte logical blocks) cleanly using upstream timing and PM8150 L17/L6/S4/L5/L9 rails. |
| SoC power and I/O | RPMh/GCC, AOSS reset, refgen regulator, SM8250 interconnect, EPSS, SPMI PMIC arbiter, apps/Adreno SMMUs, and TLMM (`gpio-reserved-ranges = <28 4>, <40 4>`). |

### Power and thermal management

| Hardware | Verified Linux path |
| --- | --- |
| PM8150B SMB5 and Gen4 | Local `qcom-pm8150b-power` driver exposes read-only `pm8150b-usb` and `pm8150b-battery` telemetry on the 4520 mAh pack. |
| Board temperature | SM8250 TSENS, PMIC die sensors and five populated ADC5 board thermistors (`cpu_board`, `quiet_board`, `usb_connector`, `charger_board`, `wifi_board` on `0x52` + GPIO5 Hi-Z). Unpopulated PM8150 `0x4c` (`xo_therm`) is omitted. [Power integration](../server-hardware.md#thermal-power-management-and-recovery) |

### Network, USB and recovery

| Hardware | Verified Linux path |
| --- | --- |
| QCA6390 | `qcom-pcie` (Gen2 x1), QMP PCIe PHY, WCN power sequencing and `ath11k_pci` load `OS1.0.3.0.TKHCNXM` firmware (`amss.bin`, `m3.bin`, `bd_k11a.elf`) and register `wlan0`. |
| USB-C | DWC3 high-speed on UTMI, SNPS USB2 PHY and PM8150B TCPM feed ConfigFS NCM (`192.168.77.2/30`) and ACM (`/dev/ttyACM0`). |
| Recovery and diagnostics | APSS watchdog (`/dev/watchdog0`), PSCI, PMIC PON (`mode-bootloader` / `mode-recovery`), PM8941 power/resin keys, PM8150 GPIO6 Volume Up, `simpledrm` bring-up console (`tty0`) and `pstore`. |

## P1 accelerators and media interfaces

| Hardware | Linux path |
| --- | --- |
| Adreno 650 and GMU | MSM DRM, SM8250 GPUCC, Adreno SMMU and QFPROM speed bins. Use stock SQE, GMU and Alioth ZAP with native Mesa Freedreno/Turnip. |
| VPU `0xaa00000` | `qcom,sm8250-venus`, SM8250 VideoCC and V4L2 mem2mem. Venus is selected for Main 10 decode on this tag. |
| Hexagon | PAS remoteproc, SMEM GLINK, FastRPC and separate MDT firmware. ADSP and CDSP are in scope. SLPI stays disabled. |

[Selected interfaces and firmware](../acceleration.md)

## Out-of-scope peripherals

- Display (`1080x2400` panel, used only via ABL `simple-framebuffer` in `bringup`), touch, QCA6390 Bluetooth (shares WLAN PMU), camera/CCI, PM8150L flash, fingerprint (`Truly/fpc`), NFC, external SDX55 cellular modem, audio/CS35L41, haptics, IR and accessory sensors remain outside the server scope while retaining shared dependencies and reserved memory.
