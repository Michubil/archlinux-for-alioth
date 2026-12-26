# Alioth server hardware

## QCA6390 Wi-Fi

Ath11k binds `0000:01:00.0` (PCIe Gen2 x1, ID `17cb:1101`, subsystem `17cb:0108`, QCA6390 hw2.0, QMI `chip_id=0x0`, `chip_family=0xb`, `board_id=0xff`) behind root port `0000:00:00.0` (`17cb:010b`). The WCN PMU sequences WLAN on TLMM 20 and retains the shared Bluetooth enable on TLMM 21. Supply assignments follow MiCode Kona and the Alioth digital-rail override.

| Rail | DT range | Shared consumers |
| --- | ---: | --- |
| PM8150 S6 | 950000–952000 µV | WLAN digital and always-on, L5 input |
| PM8150 S4 | 1800000 µV | WLAN I/O and UFS VCCQ2 |
| PM8150 S5 | 1900000–1904000 µV | WLAN RF/PCIe and L12 input |
| PM8150L S8 | 1350000–1352000 µV | WLAN RF/PCIe and L6/L9 input |

The voltage windows accommodate the upstream selector steps.

### Firmware input

The [K11A manifest](../rootfs/firmware/qca6390-k11a.files) selects files from `sources/reference/firmware/stock/modem-reference/image/qca6390/`. Both the boot image and the rootfs use `regulatory.db` and its signature from `REGDB_DIR` (default `/usr/lib/firmware`). [Firmware provenance](research/vendor.md#firmware-provenance)

Ath11k tries API 2 first. The inspected upstream file matches generic board ID 255 ahead of the K11A data. The [installer](../scripts/rootfs/stage-inputs) requires `board.bin` and rejects a competing `board-2.bin` in the manifest or base image.

The [Wi-Fi provisioning service](../rootfs/overlay/usr/lib/systemd/system/alioth-provision-wlan.service) runs the [MAC helper](../rootfs/overlay/usr/lib/alioth/alioth-provision-wlan) to read `/wlan_mac.bin` from read-only `PARTLABEL=persist` (`/dev/sda22` on this handset) and write `/etc/systemd/network/10-alioth-wlan.link`. The kernel config disables power saving by default (`# CONFIG_CFG80211_DEFAULT_PS is not set`) and iwd sets `PowerSaveDisable=*`. The live MAC matched the link file and power saving stayed off through 5 GHz association and automatic reconnect.

The [iwd driver quirk](../rootfs/overlay/etc/iwd/main.conf) sets `DefaultInterface=ath11k_pci` so iwd keeps the default interface with its provisioned address. Verify station discovery with `iwctl station wlan0 show` and `iwctl station wlan0 scan`. A direct scan with `iw` succeeded even when iwd had no station. [Target observations](research/target-unit.md#wi-fi)

### TCP congestion control and transmit queues

The kernel defaults to BBR and `fq`, with CUBIC and `fq_codel` built in for comparison. The [rootfs override](../rootfs/overlay/usr/lib/sysctl.d/90-alioth-network.conf) keeps systemd's `50-default.conf` from selecting `fq_codel` at boot. Kernel-only updates do not install this file into an existing root.

After an authorized boot, check `sysctl net.ipv4.tcp_congestion_control net.core.default_qdisc` and `tc qdisc show dev wlan0`. Expect `noqueue` on `wlan0` because Linux 7.4 mac80211 sets `IFF_NO_QUEUE` and manages its own transmit queues. The global `fq` default does not attach `fq` to this interface. Changing the defaults does not replace existing qdiscs or retune established TCP connections. Compare new outbound TCP flows under similar Wi-Fi conditions. Forwarded traffic and UDP do not use the host's TCP congestion controller.

### Receive steering

[Handset measurements](research/target-unit.md#wi-fi) showed higher LAN throughput when CPUs 4–6 handled the WLAN data interrupts.

When ath11k registers `wlan0`, a [udev rule](../rootfs/overlay/usr/lib/udev/rules.d/80-alioth-wlan.rules) starts the [receive service](../rootfs/overlay/usr/lib/systemd/system/alioth-wlan-rx.service) independently of MAC provisioning and association. The [helper](../rootfs/overlay/usr/lib/alioth/alioth-wlan-rx) assigns dedicated `DP_EXT_IRQ` vectors to CPUs 4–6 by hardware vector number. Counting unused slots keeps TX completions and the first RX ring on separate CPUs. The DesignWare PCIe controller redirects each vector to a single CPU. Shared vectors retain their driver affinity.

The helper switches the WLAN IOMMU group from `DMA` to `DMA-FQ` only when it contains exactly the QCA6390 and its SM8250 root port with the PCI addresses and IDs listed above. Batching IOTLB invalidations reduces the cost of releasing receive buffers but leaves old DMA translations usable for longer. Other groups keep their own policies. To restore strict mode, remove the WLAN batching step and reboot.

With `CONFIG_RPS=y`, the helper also sets each WLAN RX queue's `rps_cpus` mask to `70` (hexadecimal). This distributes upper-layer processing by flow, including when ath11k shares a single MSI. Cross-CPU delivery can add overhead.

The active settings are visible in `/proc/irq/<n>/effective_affinity_list`, `/sys/class/net/wlan0/device/iommu_group/type` and `/sys/class/net/wlan0/queues/rx-*/rps_cpus`.

## UFS scheduling and writeback

The kernel builds `mq-deadline` and `kyber-iosched` as modules so neither replaces `none` during early boot. Writeback throttling (WBT) is opt-in per disk. No boot service changes these settings. The [existing UFS rule](../rootfs/overlay/usr/lib/udev/rules.d/80-alioth-ufs.rules) handles DMA and clock policy separately.

For an authorized comparison, identify the parent disk of `/dev/disk/by-partlabel/userdata` with `lsblk -ndo PKNAME /dev/disk/by-partlabel/userdata`. Use `/sys/block/<disk>/queue/`, not a partition: changes affect every partition on that disk. Record the active scheduler (in brackets) and WBT setting first. Linux 7.4 can return `EINVAL` when reading `wbt_lat_usec` before WBT has been initialized.

- Load `mq-deadline` or `kyber-iosched` with `modprobe`, then select `mq-deadline`, `kyber` or `none` through `scheduler`. Compare one scheduler at a time with WBT off.
- With the scheduler held fixed, write `-1` to `wbt_lat_usec` to enable the kernel's default read latency target (2000 µs on non-rotational storage), or `0` to disable throttling. This controls buffered background writeback, not all writes or a guaranteed P99 latency.
- Compare foreground read latency and service P99 during the same buffered write workload, alongside sustained write throughput. Restore the original settings after each comparison. [Earlier UFS measurements](research/target-unit.md#ufs) cover reads, not these policies.

## Power Supply interfaces

| Supply | Verified read-only telemetry |
| --- | --- |
| `pm8150b-usb` | `present`, `online`, `status`, `input_current_limit`, `constant_charge_current` and `constant_charge_voltage` (live readings on target: `ONLINE=1`, `4400000` µV, `1500000` µA, `500000` µA ICL). |
| `pm8150b-battery` | `present`, `status`, `capacity`, `voltage_now` and `current_now` (4520 mAh pack; live readings on target: `4416736` µV, `-1464` µA, `98`%). Charge current is positive. |

The table records the [original driver](../kernel/patches/0003-power-supply-report-pm8150b-charger-and-fuel-gauge-telemetry.patch). The [monitoring extension](../kernel/patches/0007-power-supply-pm8150b-report-battery-health-and-history.patch) adds the following interfaces. The [7.4 boot](research/target-unit.md#latest-recorded-boot) exposed live telemetry but rejected the SDAM history read with `-ERANGE`; [0005](../kernel/patches/0005-nvmem-qcom-spmi-sdam-match-nvmem-size-to-raw-register-offsets.patch) addresses the `qcom-spmi-sdam` size mismatch pending handset re-verification.

- `temp` uses the signed RRADC reading in whole degrees, reported in tenths of °C. Check it against an independent reference before using it for alerts. `health` reports SMB5 battery faults and thermal state, with additional cool/warm indications outside 15–48 °C. It does not measure capacity loss.
- `power_now` uses a matching voltage/current pair and its shadow. Positive µW means net charging; negative means the pack supplies power even if USB is online. This is not USB input power. The kernel also exposes battery sensors through hwmon.
- `charge_full_design` is 4,520,000 µAh for the stock Alioth pack. `charge_full` and `cycle_count` are snapshots of the last Gen4 learned capacity and average cycle buckets in PM8150 SDAM, not live learning or the pack authenticator's counter. Missing or rejected history yields no data. The record can be stale after a battery swap.

The driver does not write SDAM, program charging thresholds, change USB current limits or enable BQ25970 fast charging.

## Thermal, power management and recovery

SM8250 TSENS provides CPU cooling maps. Three PMIC die sensors and five populated PMIC ADC5 board thermistors (`cpu_board`, `quiet_board`, `usb_connector`, `charger_board`, `wifi_board` on channel `0x52` with PM8150L GPIO5 in high impedance) report live temperatures; unpopulated `xo_therm` (`0x4c`) is omitted. EPSS/PSCI handle frequency and idle, and `qcom_wdt` exposes `/dev/watchdog0` and sysfs state.

### USB Power Delivery (disabled for kernel comparisons)

All profiles retain `pd-disable` and `typec-power-opmode = "default"` on the sink-only USB device port. The DTB checks prohibit PDOs and alternate capability sets. The PD diagnostic should report no fixed contract (exit 2) on these builds. AICL telemetry remains available independently.

The deferred PD experiment used `PDO_FIXED(5000, 3000, PDO_FIXED_USB_COMM)` from `dt-bindings/usb/pd.h` as the sole sink PDO (`0x0401912c`) and `op-sink-microwatt = <7500000>`. This matches the first entry of `qcom,default-sink-caps` in the merged Alioth stock tree. The 7.5 W operating requirement is the capability-mismatch threshold, not a request ceiling. No higher voltage, PPS, reverse power or charge pump was configured.

The [DTB checker](../scripts/dtc/check-dtb) rejects a `capabilities` child because TCPM would read its PDO sets instead of the validated connector properties. The Qualcomm TCPM port has no `set_current_limit` callback and the SMB5 driver is read-only. A 3 A contract does **not** program a 3 A input limit. Do not raise the limit independently of the contract, cable detach handling, input voltage regulation and thermal policy.

[Patch 0008](../kernel/patches/0008-power-supply-pm8150b-report-the-settled-usb-current-limit.patch) exposes `pm8150b-usb/current_max` in µA. It reads the PM8150B AICL result at `0x1108` in 50 mA steps only when the USB path is active and valid and `AICL_DONE` is set at `0x110a`. The register and scale follow MiCode `smb5-reg.h` and `smb5_pm8150b_params.icl_stat`. An offline or unsettled input returns `ENODATA`. This limit is distinct from both `input_current_limit` (configured ICL) and measured current.

On a new rootfs, run [alioth-pd-status](../rootfs/overlay/usr/lib/alioth/alioth-pd-status) as `/usr/lib/alioth/alioth-pd-status` for a read-only comparison. A kernel-only deployment needs the tool separately. It checks two samples one second apart. Exit 0 means the reported limits are consistent, not that the charger draws the negotiated power. Exit 1 flags a limit above its upstream ceiling; exit 2 means the contract or limits could not be confirmed, including non-PD fallback. This diagnostic does not enforce current limits.

After an authorized boot with a PD source rated for 5 V / 3 A and a suitable C-to-C cable, compare `/sys/class/typec/port*/power_operation_mode`, `tcpm-source-psy-*/{usb_type,voltage_now,current_now}` under `/sys/class/power_supply/` and `pm8150b-usb/input_current_limit`. TCPM reports contract settings, not measured bus current. Use an inline USB meter for actual input power. Check non-PD fallback, reconnect and USB NCM separately. [Earlier measurements](research/target-unit.md#cpu-and-thermal-measurements)
