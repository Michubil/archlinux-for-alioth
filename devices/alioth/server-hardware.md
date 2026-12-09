# Alioth server hardware

## QCA6390 Wi-Fi

Ath11k binds PCIe ID `17cb:1101`. The WCN PMU sequences WLAN on TLMM 20 and retains the shared Bluetooth enable on TLMM 21. Supply assignments follow MiCode Kona and the Alioth digital-rail override. [Vendor wiring](research/vendor.md#board-wiring)

| Rail | DT range | Shared consumers |
| --- | ---: | --- |
| PM8150 S6 | 950000–952000 µV | WLAN digital and always-on, L5 input |
| PM8150 S4 | 1800000 µV | WLAN I/O and UFS VCCQ2 |
| PM8150 S5 | 1900000–1904000 µV | WLAN RF/PCIe and L12 input |
| PM8150L S8 | 1350000–1352000 µV | WLAN RF/PCIe and L6/L9 input |

The voltage windows accommodate the upstream selector steps.

### Firmware input for the first K40 image

The [K11A manifest](firmware/qca6390-k11a.files) maps the stock China `bd_k11a.elf` to ath11k's `board.bin`. The packer reads the original extracted stock files. Use the staging command below for a manual firmware tree. A matching `board-2.bin` record can supersede `board.bin`. Create an API 2 record for `Xiaomi_Redmi_K40` only after observing the PCI subsystem and QMI chip/board IDs. Global and India variants have distinct vendor BDFs. QCA6390 hw2.0 uses the distro `regulatory.db` and `regulatory.db.p7s` through cfg80211. [Firmware provenance](research/vendor.md#firmware-provenance)

```sh
source_dir="$PWD/sources/reference/firmware/stock/modem-reference/image/qca6390"
firmware_dir="$PWD/out/alioth/firmware/ath11k/QCA6390/hw2.0"
(
    set -e
    install -d "$firmware_dir"
    while read -r source_file firmware_file; do
        install -m 0644 "$source_dir/$source_file" "$firmware_dir/$firmware_file"
    done < devices/alioth/firmware/qca6390-k11a.files
)
```

## Power Supply interfaces

| Supply | Read-only observations |
| --- | --- |
| `pm8150b-usb` | `present`, `online`, `status`, `input_current_limit`, `constant_charge_current` and `constant_charge_voltage`. Limits are programmed settings. |
| `pm8150b-battery` | `present`, `status`, `capacity`, `voltage_now` and `current_now`. Charge current is positive. Capacity is a linear reading of the ready gauge. |

SMB5 supplies telemetry. The project has no charge-control policy, battery-temperature conversion or BQ25970 fast-charge integration. The vendor 4.48 V/6 A pack figures, 3 A USB input limit and 33 W accessory rating apply at different points in the stock path. A valid USB input or paused charger does not establish battery isolation or operation without the battery. [Telemetry patch](patches/0002-power-supply-add-pm8150b-telemetry.patch) · [Stock power wiring](research/vendor.md#board-wiring)

## Thermal, power management and recovery

SM8250 TSENS provides CPU cooling maps. PMIC die trips and board IIO thermistors provide separate signals. Wi-Fi temperature uses ADC channel `0x52` with PM8150L GPIO5 in high impedance. EPSS/PSCI handle frequency and idle, and the SM8250 APSS watchdog exposes state through sysfs. VBUS restore after shutdown depends on the PMIC and ABL. [Server findings](../../docs/review-grok-project.md#production-and-hardware)

## Hardware confirmation

- Record PCI/QMI IDs, BDF, regulatory state and MAC source. Check 5 GHz/802.11ax, reconnect, ASPM, UFS runtime PM and the shared L5 rail under load.
- Confirm the pack profile, telemetry/current sign, connector and battery temperatures and SMB5 watchdog behavior. Establish safe limits from the unit's power path and adapter.
- Verify sustained cooling, adapter removal and restore, clean shutdown, watchdog reset and Ramoops retention before unattended operation.
