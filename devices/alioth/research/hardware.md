# Redmi K40 hardware and Linux 7.3.7 coverage

The target specification is Snapdragon 870, 8 GB LPDDR5 and 128 GB UFS 3.1. Confirm the actual RAM map, UFS part and board variants on the unit. [Stock evidence](vendor.md) · [Source revisions](sources.md)

## P0 server and bring-up hardware

### Core platform and storage

| Hardware | Linux path and board evidence |
| --- | --- |
| CPU and interrupts | SM8250 models four Cortex-A55 and four Cortex-A77 CPUs in 4+3+1 frequency domains. PSCI/SMCCC, GICv3, the architectural timer and Qualcomm PDC come from the SoC tree. |
| RAM and firmware | ABL and secure firmware establish DRAM, SMEM and the RPMh command DB. Linux consumes the live FDT and keeps fixed carveouts from the stock board and SoC trees. [Reservations](vendor.md#reserved-memory-in-the-vendor-source) |
| UFS `1d84000` | `SCSI_UFS_QCOM`, QMP UFS PHY and SCSI disk support. The Xiaomi common DTS supplies regulator phandles and the board adds private HS-G4 timing. [Board wiring](vendor.md#board-wiring) |
| SoC power and I/O | RPMh/GCC, AOSS, SM8250 interconnect, EPSS, SPMI PMIC arbiter and TLMM. Retain the apps and Adreno SMMUs and the shared rail dependencies. QUP GENI supplies buses such as SE15 I²C and SE6 UART. |

### Power and thermal management

| Hardware | Linux path and board evidence |
| --- | --- |
| PM8150B SMB5 and Gen4 | MiCode and the stock overlay provide SPMI addresses, IRQs and charger/gauge encodings. The local Power Supply driver implements telemetry. FMT/GY profiles, DS28E16 battery identity, JEITA and the BQ25970 pump remain outside that driver. |
| Board temperature | SM8250 TSENS, Qualcomm SPMI temperature alarm and ADC5. The vendor overlay supplies XO, charger, connector and WLAN wiring, including Wi-Fi ADC `0x52` and GPIO5. [Power integration](../server-hardware.md#thermal-power-management-and-recovery) |

### Network, USB and recovery

| Hardware | Linux path and board evidence |
| --- | --- |
| QCA6390 | Qualcomm PCIe/QMP plus ath11k, MHI/QRTR and WCN power sequencing. CNSS2 and the stock firmware provide module wiring and K11A board data. |
| USB-C | DWC3/DWC3 Qualcomm, SNPS USB2 PHY and PM8150B TCPM feed ConfigFS ACM/NCM. Stock includes FSA4480 at I²C `0x42` for SBU modes. |
| Recovery and diagnostics | APSS watchdog, PSCI, PMIC PON, PM8941 power key, GPIO Keys and Pstore/Ramoops. Stock common DTS uses PM8150 GPIO6 for Volume Up. Live reference FDT evidence defines the Ramoops interval. |

## P1 accelerators and media interfaces

| Hardware | Linux path |
| --- | --- |
| Adreno 650 and GMU | MSM DRM, SM8250 GPUCC, Adreno SMMU and QFPROM speed bins. Use stock SQE, GMU and Alioth ZAP with native Mesa Freedreno/Turnip. |
| VPU `0xaa00000` | `qcom,sm8250-venus`, SM8250 VideoCC and V4L2 mem2mem. Venus is selected for Main 10 decode on this tag. |
| Hexagon | PAS remoteproc, SMEM GLINK, FastRPC and separate MDT firmware. ADSP and CDSP are in scope. SLPI stays disabled. |

[Selected interfaces and firmware](../acceleration.md)

## Optional and out-of-scope peripherals

- Display and touch use vendor DSI/panel and FocalTech paths. Community work carries AMS667XX01 and FT8756 support. Check the populated revision if local display or touch becomes required.
- QCA6390 Bluetooth uses QUP SE6 and shares the WLAN PMU. Keep that PMU for Wi-Fi.
- Camera/CCI, PM8150L flash, fingerprint, NFC, cellular/GNSS, audio/CS35L41, haptics, IR and accessory sensors remain outside the server scope. Retain shared dependencies and reserved memory.
