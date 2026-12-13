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

Both boot packers and the rootfs builder read the China `OS1.0.3.0.TKHCNXM` extracts directly from `sources/reference/firmware/stock/modem-reference/image/qca6390/`. The [K11A manifest](firmware/qca6390-k11a.files) maps `bd_k11a.elf` to `board.bin`, `amss20.bin` to `amss.bin` and retains `m3.bin`. The builders also read `regulatory.db` and `regulatory.db.p7s` from `REGDB_DIR`, which defaults to `/usr/lib/firmware`. [Firmware provenance](research/vendor.md#firmware-provenance)

On the first mainline boot, ath11k loaded `WLAN.HST.1.0.1.r1-01134-QCAHSTSWPL_SILICONZ-1.586138.2.619465.3` and registered `wlan0` with an all-zero MAC. The upstream `linux-firmware` file `board-2.bin` matches generic `bus=pci,qmi-chip-id=0,qmi-board-id=255` ahead of `board.bin`. Keep the K11A `board.bin` unshadowed or generate a matching `Xiaomi_Redmi_K40` API 2 entry.

The [Wi-Fi provisioning service](overlay/etc/systemd/system/alioth-provision-wlan.service) runs the [MAC helper](tools/alioth-provision-wlan) to read `/wlan_mac.bin` from read-only `PARTLABEL=persist` (`/dev/sda22` on this handset) and write `/etc/systemd/network/10-alioth-wlan.link`. The kernel config disables power saving by default (`# CONFIG_CFG80211_DEFAULT_PS is not set`) and iwd sets `PowerSaveDisable=*`. The live MAC matched the link file and power saving stayed off through 5 GHz association and automatic reconnect.

The [iwd driver quirk](overlay/etc/iwd/main.conf) sets `DefaultInterface=ath11k_pci` so iwd keeps the default interface with its provisioned address. Verify station discovery with `iwctl station wlan0 show` and `iwctl station wlan0 scan`. A direct scan with `iw` succeeded even when iwd had no station. [Target observations](research/target-unit.md#wi-fi-station-discovery)

## Power Supply interfaces

| Supply | Verified read-only telemetry |
| --- | --- |
| `pm8150b-usb` | `present`, `online`, `status`, `input_current_limit`, `constant_charge_current` and `constant_charge_voltage` (live readings on target: `ONLINE=1`, `4400000` µV, `1500000` µA, `500000` µA ICL). |
| `pm8150b-battery` | `present`, `status`, `capacity`, `voltage_now` and `current_now` (4520 mAh pack; live readings on target: `4416736` µV, `-1464` µA, `98`%). Charge current is positive. |

SMB5 supplies read-only telemetry. The project has no charge-control policy, battery-temperature conversion or BQ25970 fast-charge integration. [Telemetry patch](patches/0002-power-supply-add-pm8150b-telemetry.patch)

## Thermal, power management and recovery

SM8250 TSENS provides CPU cooling maps. Three PMIC die sensors and five populated PMIC ADC5 board thermistors (`cpu_board`, `quiet_board`, `usb_connector`, `charger_board`, `wifi_board` on channel `0x52` with PM8150L GPIO5 in high impedance) report live temperatures; unpopulated `xo_therm` (`0x4c`) is omitted. EPSS/PSCI handle frequency and idle, and `qcom_wdt` exposes `/dev/watchdog0` and sysfs state.

## Remaining verification

- Verify SSH after an IPv6 prefix change and PCIe ASPM behavior under sustained traffic.
- Verify sustained thermal behavior and battery current on the production supply, adapter removal and restoration, clean power-off and watchdog reset. The NAS USB connection supplied a 500 mA input limit and the battery discharged under all-core load. [Production measurements](research/target-unit.md#cpu-and-thermal-measurements)
