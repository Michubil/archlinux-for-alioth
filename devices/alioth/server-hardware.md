# Alioth server hardware

## QCA6390 Wi-Fi

Ath11k binds `0000:01:00.0` (PCIe Gen2 x1, ID `17cb:1101`, subsystem `17cb:0108`, QCA6390 hw2.0, QMI `chip_id=0x0`, `chip_family=0xb`, `board_id=0xff`) behind root port `0000:00:00.0` (`17cb:010b`). The WCN PMU sequences WLAN on TLMM 20 and retains the shared Bluetooth enable on TLMM 21. Supply assignments follow MiCode Kona and the Alioth digital-rail override. [Target capture](research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup)

| Rail | DT range | Shared consumers |
| --- | ---: | --- |
| PM8150 S6 | 950000–952000 µV | WLAN digital and always-on, L5 input |
| PM8150 S4 | 1800000 µV | WLAN I/O and UFS VCCQ2 |
| PM8150 S5 | 1900000–1904000 µV | WLAN RF/PCIe and L12 input |
| PM8150L S8 | 1350000–1352000 µV | WLAN RF/PCIe and L6/L9 input |

The voltage windows accommodate the upstream selector steps.

### Firmware input

The [K11A manifest](firmware/qca6390-k11a.files) selects files from `sources/reference/firmware/stock/modem-reference/image/qca6390/`. Both boot profiles and the rootfs use `regulatory.db` and its signature from `REGDB_DIR` (default `/usr/lib/firmware`). [Firmware provenance](research/vendor.md#firmware-provenance)

Ath11k tries API 2 first. The inspected upstream file matches generic board ID 255 ahead of the K11A data. The [installer](../../scripts/check-image-inputs) requires `board.bin` and rejects a competing `board-2.bin` in the manifest or base image.

The [Wi-Fi provisioning service](overlay/etc/systemd/system/alioth-provision-wlan.service) runs the [MAC helper](tools/alioth-provision-wlan) to read `/wlan_mac.bin` from read-only `PARTLABEL=persist` (`/dev/sda22` on this handset) and write `/etc/systemd/network/10-alioth-wlan.link`. The kernel config disables power saving by default (`# CONFIG_CFG80211_DEFAULT_PS is not set`) and iwd sets `PowerSaveDisable=*`. The live MAC matched the link file and power saving stayed off through 5 GHz association and automatic reconnect.

The [iwd driver quirk](overlay/etc/iwd/main.conf) sets `DefaultInterface=ath11k_pci` so iwd keeps the default interface with its provisioned address. Verify station discovery with `iwctl station wlan0 show` and `iwctl station wlan0 scan`. A direct scan with `iw` succeeded even when iwd had no station. [Target observations](research/target-unit.md#wi-fi-station-discovery)

### Receive steering

Production uses CPUs 4–6 for WLAN data processing. The [handset measurements](research/target-unit.md#wi-fi-receive-steering) compare IRQ placement and DMA batching separately. The operator reported the best efficiency on these cores.

When ath11k registers `wlan0`, a [udev rule](overlay/etc/udev/rules.d/80-alioth-wlan.rules) starts the [receive service](overlay/etc/systemd/system/alioth-wlan-rx.service) independently of MAC provisioning and association. The [helper](tools/alioth-wlan-rx) assigns dedicated `DP_EXT_IRQ` vectors to CPUs 4–6 by hardware vector number. Counting unused slots keeps TX completions and the first RX ring on separate CPUs. The DesignWare PCIe controller redirects each vector to a single CPU. Shared vectors retain their driver affinity.

The helper switches the WLAN IOMMU group from `DMA` to `DMA-FQ` only when it contains exactly the QCA6390 and its SM8250 root port with the PCI addresses and IDs listed above. Batching IOTLB invalidations reduces the cost of releasing receive buffers but leaves old DMA translations usable for longer. Other groups keep their own policies. To restore strict mode, remove the WLAN batching step and reboot. [Download measurements](research/target-unit.md#wi-fi-dma-batching) · [LAN throughput](research/target-unit.md#wi-fi-lan-throughput)

With `CONFIG_RPS=y`, the helper also sets each WLAN RX queue's `rps_cpus` mask to `70` (hexadecimal). This distributes upper-layer processing by flow, including when ath11k shares a single MSI. Cross-CPU delivery can add overhead.

After reboot or reconnect, check the dedicated IRQs in `/proc/irq/<n>/effective_affinity_list`, the group mode in `/sys/class/net/wlan0/device/iommu_group/type` and each queue mask in `/sys/class/net/wlan0/queues/rx-*/rps_cpus`. For comparisons against the [download baseline](research/target-unit.md#wi-fi-download-baseline), record `DMA` and `DMA-FQ` separately and compare changes in `/proc/interrupts` and `NET_RX` in `/proc/softirqs` under load.

## Power Supply interfaces

| Supply | Verified read-only telemetry |
| --- | --- |
| `pm8150b-usb` | `present`, `online`, `status`, `input_current_limit`, `constant_charge_current` and `constant_charge_voltage` (live readings on target: `ONLINE=1`, `4400000` µV, `1500000` µA, `500000` µA ICL). |
| `pm8150b-battery` | `present`, `status`, `capacity`, `voltage_now` and `current_now` (4520 mAh pack; live readings on target: `4416736` µV, `-1464` µA, `98`%). Charge current is positive. |

The table records the [original driver](patches/0002-power-supply-add-pm8150b-telemetry.patch). The [monitoring extension](patches/0011-power-supply-pm8150b-battery-monitoring.patch) adds the following interfaces. The [7.4 boot](research/target-unit.md#linux-740-production-boot) exposed live telemetry but rejected the SDAM history read with `-ERANGE`; [0012](patches/0012-nvmem-qcom-spmi-sdam-match-register-offset-window.patch) addresses the `qcom-spmi-sdam` size mismatch pending handset re-verification.

- `temp` uses the signed RRADC reading in whole degrees, reported in tenths of °C. Check it against an independent reference before using it for alerts. `health` reports SMB5 battery faults and thermal state, with additional cool/warm indications outside 15–48 °C. It does not measure capacity loss.
- `power_now` uses a matching voltage/current pair and its shadow. Positive µW means net charging; negative means the pack supplies power even if USB is online. This is not USB input power. The kernel also exposes battery sensors through hwmon.
- `charge_full_design` is 4,520,000 µAh for the stock Alioth pack. `charge_full` and `cycle_count` are snapshots of the last Gen4 learned capacity and average cycle buckets in PM8150 SDAM, not live learning or the pack authenticator's counter. Missing or rejected history yields no data. The record can be stale after a battery swap.

The driver does not write SDAM, program charging thresholds, change USB current limits or enable BQ25970 fast charging.

## Thermal, power management and recovery

SM8250 TSENS provides CPU cooling maps. Three PMIC die sensors and five populated PMIC ADC5 board thermistors (`cpu_board`, `quiet_board`, `usb_connector`, `charger_board`, `wifi_board` on channel `0x52` with PM8150L GPIO5 in high impedance) report live temperatures; unpopulated `xo_therm` (`0x4c`) is omitted. EPSS/PSCI handle frequency and idle, and `qcom_wdt` exposes `/dev/watchdog0` and sysfs state.

During the recorded USB test, input current was limited to 500 mA and the battery discharged under all-core load. Check the current limit with the intended power supply. [Measurements](research/target-unit.md#cpu-and-thermal-measurements) · [Pending checks](research/target-unit.md#remaining-follow-ups)
