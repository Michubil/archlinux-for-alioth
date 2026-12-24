# Target Redmi K40 unit hardware capture

Hardware observations from the Redmi K40 (`alioth`) attached to the NAS. The original inventory and first boot were captured on 2026-12-09. See the [2026-12-12 production boot](#first-production-boot-on-linux-738) for the installed system. [Hardware inventory](hardware.md) · [Stock vendor evidence](vendor.md)

## Device identity and installed stack

| Property | Target observation | Project alignment |
| --- | --- | --- |
| Model / SKU | `M2012K11AC`, `ro.boot.hwc=CN`, `ro.boot.hwlevel=MP`, `ro.boot.hwversion=9.9.0`, `ro.boot.product.hardware.sku=nfc` | Matches China Redmi K40 (`K11A`) target and WLAN BDF selection |
| SoC / revision | `SM8250` (`hw_platform=ALIOTH`, `soc_id=356`, `revision=2.1`, `platform_subtype_id=0`) | Matches `qcom,msm-id = <QCOM_ID_SM8250 0x20001>` |
| PMIC | `pmic_model=65566`, `pmic_die_revision=196608` | Standard SM8250 PM8150/PM8150B/PM8150L set |
| CPU domains | 4+3+1: `cpu0..3` 1804.8 MHz, `cpu4..6` 2419.2 MHz, `cpu7` 3187.2 MHz | Full Snapdragon 870 OPP layout |
| Memory / storage | `MemTotal: 7784828 kB` (8 GB LPDDR5), 128 GB UFS on `1d84000.ufshc` (6 LUNs `sda`–`sdf`) | Confirms 8 GB / 128 GB variant |
| Active OS / kernel | crDroid 11.16 (Android 15, `BP1A.250505.005`), kernel `4.19.322~InfiniR_Alioth_v2.99_KSUN_raystef66` | Slot A Android base; KernelSU Next `v1.0.9` root enabled for `adb shell su` (`bootctl` + `dd` to `boot_b`) |
| Active slot / DT indices | `ro.boot.slot_suffix=_a`, `ro.boot.dtb_idx=0`, `ro.boot.dtbo_idx=0`, Virtual A/B enabled | Fastboot confirms `current-slot: a`, `snapshot-update-status: none`, `unlocked: yes` |

`ro.boot.flash.locked=1`, `ro.boot.verifiedbootstate=green`, and `ro.boot.vbmeta.device_state=locked` are spoofed by the running third-party stack; Bootloader Fastboot confirms the real device state below.

## Bootloader Fastboot state (`fastboot getvar`)

Captured directly from UEFI Bootloader Fastboot (`is-userspace: no`, `kernel: uefi`) without writing to any partition:

| Variable | Target observation | Notes |
| --- | --- | --- |
| `product` / `variant` | `alioth` / `SM8 UFS` | Confirms target board and UFS boot storage |
| `hw-revision` | `20001` | Matches Kona v2.1 (`0x20001`) in board DTS |
| `unlocked` / `secure` / `anti` | `yes` / `yes` / `1` | Bootloader unlocked; anti-rollback index 1 |
| `version-bootloader` / `version-baseband` | *(blank)* / *(blank)* | Expected for installed Alioth ABL |
| `current-slot` / `slot-count` | `a` / `2` | Active slot A |
| `slot-a` metadata | `successful: yes`, `unbootable: no`, `retry-count: 6` | Only currently bootable Android slot |
| `slot-b` metadata | `successful: yes`, `unbootable: yes`, `retry-count: 6` | Initial state before the first slot B installation |
| `snapshot-update-status` | `none` | No pending Virtual A/B snapshot merge |
| `max-download-size` | `805306368` (768 MiB) | Far above the 128 MiB bring-up image cap |
| `erase-block-size` / `logical-block-size` | `0x1000` / `0x1000` (4 KiB) | Matches `BOOT_PAGE_SIZE=4096` |
| `off-mode-charge` / `charger-screen-enabled` | `0` / `0` | Off-mode charger screen disabled in ABL |
| `battery-soc-ok` / `battery-voltage` | `yes` / `4411` mV | Healthy battery voltage at capture |

Key partition sizes verified from `fastboot getvar all`:
- `boot_a` / `boot_b`: `0xC000000` (192 MiB)
- `vendor_boot_a` / `vendor_boot_b`: `0x6000000` (96 MiB)
- `dtbo_a` / `dtbo_b`: `0x2000000` (32 MiB)
- `vbmeta_a` / `vbmeta_b`: `0x20000` (128 KiB)
- `abl_a` / `abl_b`: `0x200000` (2 MiB)
- `super`: `0x220000000` (8.5 GiB), `userdata` (`f2fs`): `0x1A92FFB000` (~106.3 GiB), `persist` / `persistbak`: `0x4000000` (64 MiB each)

## Resident firmware versions

Read from `/sys/devices/soc0/images`, `ro.vendor.build.fingerprint`, and `gsm.version.baseband`:

| Image / subsystem | Target unit version | Reference baseline (`OS1.0.3.0.TKHCNXM`) |
| --- | --- | --- |
| Vendor base | `Redmi/alioth/alioth:13/TKQ1.221114.001/V816.0.3.0.TKHCNXM:user/release-keys` | Matches `OS1.0.3.0.TKHCNXM` |
| XBL / Boot (`00`) | `BOOT.XF.3.2-00304-SM8250-2` (`Soc8250LAA`) | Installed ABL/XBL baseline |
| TrustZone (`01`) | `TZ.XF.5.8-00226` (`DARAANAAA`) | Installed TZ baseline |
| ADSP (`12`) | `ADSP.HT.5.3-00589-SM8250-1` | Exact match |
| CVP (`14`) | `CVP.VPU.1.0-00050-PROD-1` | Installed CVP baseline |
| SLPI (`15`) | `SLPI.HY.3.0-00253-SM8250AZL-1` | Exact match |
| CDSP (`16`) | `CDSP.HT.2.3-00584-SM8250-1.418756.2.440287.1` | Exact match |
| NPU (`17`) | `NPU.FW.2.0-00166-SM8250_NPU_PACK-2` | Installed NPU baseline |
| Baseband | `2.5.c1-gl-21664.3-0505_1150_4da4005ddd` | External SDX55 (`esoc0`) |

Registered `msm_subsys` entries: `adsp`, `cdsp`, `venus`, `slpi`, `spss`, `cvpss`, `a650_zap`, `wlan`, `esoc0`, `npu`, `ipa_fws`, and `ipa_uc`.

## Power, thermal, PCIe and storage observations

### Power supply and battery pack

- Present `/sys/class/power_supply` nodes: `battery`, `bms`, `usb`, `dc`, `main`, `pc_port`, `bq2597x-standalone`, and `batt_verify` (DS28E16).
- `dumpsys battery` confirms a **4520 mAh** Li-poly pack (`Design capacity: 4520000` µAh, current `Maximum capacity: 4183000` µAh, `voltage: 4464` mV, `temperature: 295` = 29.5 °C), ruling out the 5000 mAh Sun profile.
- While USB-powered, `pm8150b-ibat-lvl0/1` reads `-234` mA, consistent with Qualcomm's negative-charge current convention that the mainline `qcom-pm8150b-power` driver negates to Linux's positive-charge convention.

### Board thermistors (`thermal_zone` readings)

| Zone | Stock PMIC / ADC channel | Target reading | Status |
| --- | --- | ---: | --- |
| `pm8150_tz` / `pm8150b_tz` / `pm8150l_tz` | PMIC die sensors | 31.9 / 31.4 / 32.6 °C | Populated |
| `xo-therm-adc` | PM8150 `0x4c` (`ADC5_XO_THERM_100K_PU`) | `-40000` m°C (-40.0 °C) | **Open / unpopulated**; omitted from board DTS (XO sensing is on `modem1_xo`, 30.0 °C) |
| `cpu_therm` | PM8150 `0x4d` | 31.3 °C | Populated (`cpu_board_therm`) |
| `quiet_therm` | PM8150 `0x4e` | 30.6 °C | Populated (`quiet_board_therm`) |
| `wireless_therm` | PM8150B `0x4d` | `-40000` m°C (-40.0 °C) | Open / unpopulated (already omitted) |
| `conn_therm` | PM8150B `0x4f` | 30.6 °C | Populated (`usb_connector_therm`) |
| `pa_therm0` / `pa_therm1` | PM8150L `0x4d` / `0x4e` | 30.8 / 30.7 °C | Populated (cellular PA, out of server scope) |
| `charger_therm0` | PM8150L `0x4f` | 31.1 °C | Populated (`charger_board_therm`) |
| `wifi_therm` | PM8150L `0x52` + GPIO5 Hi-Z | 31.1 °C | Populated (`wifi_board_therm`) |
| `battery` / `bms` | Fuel gauge | 29.5 °C | Populated |

### PCIe, WLAN and partitions

- Two PCIe hierarchies enumerate: `0000:00:00.0` / `0000:01:00.0` (QCA6390 WLAN) and `0002:00:00.0` / `0002:01:00.0` (external SDX55 modem).
- `wlan0` operates on 5 GHz 802.11ax (5200 MHz, 1200 Mbps, driver country `CN`, 5 GHz channels 36–64 and 149–165).
- `/dev/block/by-name` confirms the standard A/B GPT layout (`boot_a/b`, `vendor_boot_a/b`, `dtbo_a/b`, `vbmeta_a/b`, `vbmeta_system_a/b`, `abl_a/b`, `super`, `persist`, `userdata`).

### Live `reserved-memory` node inventory

Directory listing of `/sys/firmware/devicetree/base/reserved-memory` on the running Android kernel contains 34 child nodes:

`adsp_region`, `cdsp_region`, `cdsp_secure_heap`, `cnss_wlan_region`, `cont_splash_region@9c000000`, `dfps_data_region@9e300000`, `disp_rdump_region@9c000000`, `hyp_region`, `linux,cma`, `mailbox_region`, `mem_dump_region`, `pil_adsp_region`, `pil_camera_region`, `pil_cdsp_region`, `pil_cvp_region`, `pil_gpu_region`, `pil_ipa_fw_region`, `pil_ipa_gsi_region`, `pil_npu_region`, `pil_slpi_region`, `pil_spss_region`, `pil_video_region`, `pil_wlan_fw_region`, `qseecom_region`, `qseecom_ta_region`, `removed_region`, `res_xbl_uefi_log_region`, `reserved-memory`, `sdsp_region`, `secure_display_region`, `smem_region`, `sp_region`, `user_contig_region`, `xbl_aop_region`.

The running Android kernel's DT omits a `ramoops` node. Mainline `/proc/iomem` confirms `0xb0000000–0xb00fffff` is cleanly reserved without overlap; warm-reset retention remains to be verified.

### Out-of-scope peripheral BOM (archived reference)

- Display: 1080×2400 60/120 Hz, `ro.vendor.display.paneltype=2`
- Fingerprint: `Truly` / `fpc`
- Cameras: rear wide `sunny_imx582`, ultra-wide `ofilm_imx355`, macro `ofilm_hi556`, front `sunny_s5k3t2`

## First RAM boot attempt (`fastboot boot`)

Tested on 2026-12-09 with `7.3.7-alioth-bringup` (`boot.img`, 11,616,256 bytes, header v0, 4096-byte pages, gzipped `Image` + appended `sm8250-xiaomi-alioth.dtb`) on `current-slot: a` with stock `dtbo_a` untouched:

- Host output: `Sending 'boot.img' (11344 KB) OKAY [0.262s]`, `Booting OKAY [0.296s]`.
- NAS kernel log (`journalctl -k`): **no USB disconnect occurred**; the handset remained in the Fastboot command loop (`18d1:d00d`, `fastboot devices` and `getvar` stayed responsive).
- Post-attempt slot verification: `current-slot: a`, `slot-successful:a: yes`, `slot-unbootable:a: no`, `slot-retry-count:a: 6` (unchanged); `slot-unbootable:b: yes` (unchanged).
- Conclusion: the no-write `fastboot boot` path is blocked on the installed Alioth ABL while the active slot retains its stock DTBO, matching community observations on `alioth` (`steamosforalioth` / `pmaports-alioth`). Mainline bring-up on this unit requires using the inactive slot (`erase dtbo_b` + `flash boot_b` + `--set-active=b`) while keeping slot A intact.

## First mainline bring-up (slot B, `7.3.7-alioth-bringup`)

Verified on 2026-12-09 by keeping slot A untouched and flashing the `bringup` image (`boot.img`, 11,800,576 bytes, `BOOT_RAMDISK_OFFSET=0x02000000`, `simple-framebuffer` + `fbcon`) to inactive `boot_b` with `dtbo_b` erased:

- **Bring-up root causes resolved on hardware**:
  - `BOOT_RAMDISK_OFFSET=0x01000000` (16 MiB) overlapped the ~18.5 MiB uncompressed `Image` and hung at the Redmi splash; raising `BOOT_RAMDISK_OFFSET=0x02000000` (32 MiB) allowed the kernel to boot.
  - Omitting `gpio-reserved-ranges = <28 4>, <40 4>;` from `&tlmm` caused an immediate TrustZone/XPU hard hang during `sm8250-pinctrl` (`f100000.pinctrl`) `probe()`. Adding `gpio-reserved-ranges = <28 4>, <40 4>;` resolved the hang cleanly.
- **Boot and USB gadget**: Kernel `7.3.7-alioth-bringup` booted to BusyBox initramfs in ~10 s with zero deferred probes (`/sys/kernel/debug/devices_deferred` empty). Both USB NCM (`192.168.77.2/30`, Dropbear SSH responding, ~3 ms ping) and USB ACM (`/dev/ttyACM0`, root shell) enumerated on the NAS host.
- **UFS (`1d84000.ufshc`)**: Probed Western Digital **`WDC SDINFDK4-128G`** (`rev=1270`, `manufacturer_id=0x0145`, `life_time_estimation_a=0x01`, `life_time_estimation_b=0x01`, `eol_info=0x01`) with all six 4096-byte logical block LUNs (`sda`–`sdf`: 125.5 GB, 16 MiB, 16 MiB, 32 MiB, 2.13 GiB, 64 MiB).
- **PCIe and QCA6390 WLAN (`1c00000.pcie`, `ath11k_pci`)**: Trained at PCIe Gen2 x1 (`0000:00:00.0` `17cb:010b` root port, `0000:01:00.0` `17cb:1101` subsys `17cb:0108` `qca6390 hw2.0`), loaded the staged `OS1.0.3.0.TKHCNXM` firmware (`WLAN.HST.1.0.1.r1-01134-QCAHSTSWPL_SILICONZ-1.586138.2.619465.3`), and registered `wlan0` (all-zero MAC pending persistent MAC provisioning).
- **PM8150B telemetry and Type-C (`0002-power-supply-add-pm8150b-telemetry.patch`)**: `pm8150b-battery` (`STATUS=Full`, `4416736` µV, `-1464` µA, `98`%), `pm8150b-usb` (`ONLINE=1`, `4400000` µV / `1500000` µA charge limits, `500000` µA input limit), and `pm8150b-typec` (`port0` + `port0-partner`, `5000000` µV) all probed without errors.
- **Board thermistors and watchdog**: All five populated PMIC ADC5 board thermistors (`cpu_board`, `quiet_board`, `usb_connector`, `charger_board`, `wifi_board`: 34.5–38.0 °C), three PMIC die sensors, all SoC TSENS zones, and `qcom_wdt` (`/dev/watchdog0` at `17c10000.watchdog`) probed cleanly.
- **Live `/proc/iomem` RAM banks**: `0x80894000–0x808fffff`, `0x85e00000–0x861fffff`, `0x8681c000–0x868fffff`, `0x92700000–0x9bffffff`, `0x9e400000–0xafffffff`, `0xb0100000–0xb03fffff`, `0xb1400000–0xbbafffff`, `0xc0000000–0x27fffffff` (with `0x9c000000–0x9e3fffff` reserved for `simpledrm` and `0xb0000000–0xb00fffff` reserved for `ramoops`).

## Rooted slot A captures (`adb shell su`)

Captured read-only from slot A Android after enabling KernelSU Next `v1.0.9`:

- **`bootctl` HAL**: `android.hardware.boot@1.2::IBootControl` active (`slot 0` current/bootable/successful; `slot 1` bootable, `successful=0`).
- **Live `/sys/firmware/fdt`** (`904,175` bytes): all 22 fixed hardware reservations (`0x80000000–0xb13fffff`) match the mainline DTB byte-for-byte; `0xb0000000–0xb00fffff` (`ramoops`) sits cleanly in the free 4 MiB gap before `0xb0400000` (`disp_rdump_region`).
- **Factory WLAN MAC source**: `/dev/block/sda22` (`PARTLABEL=persist`, `ext4`), file `/wlan_mac.bin` (18 bytes, format `wlan0=<12-hex-MAC>`).
- **Exact block device mapping**: `boot_a` = `sde12`, `boot_b` = `sde37`, `dtbo_a` = `sde18`, `dtbo_b` = `sde43`, `persist` = `sda22`, `super` = `sda30`, `userdata` = `sda35`.

## Slot B retest on Linux 7.3.8

On 2026-12-12, the NAS hosted the K40 over USB for two `boot_b` updates. Before each write, root ADB confirmed that all 32 MiB of `dtbo_b` read as zero. Bootloader Fastboot reported `product:alioth`, `unlocked:yes`, `current-slot:a`, `slot-unbootable:a:no`, `slot-successful:a:yes` and `snapshot-update-status:none`. The kernel and BusyBox initramfs ran from RAM with `androidboot.slot_suffix=_b`.

### Startup and recovery

- On the initial image, the NAS enumerated NCM and ACM. The first NCM connection stalled with 27 RX packets and zero TX packets on `debug0`. Cycling the NAS interface alone failed to restore traffic. Cycling `debug0` over ACM restored ping and key-only Dropbear SSH. Two subsequent boots of the same image connected directly.
- A normal restart with `/sys/kernel/reboot/mode=cold` left pstore empty. Selecting `warm` for the next restart preserved both console and kernel records in the 1 MiB Ramoops region at `0xb0000000`. A RAM-only `LINUX_REBOOT_CMD_RESTART2` request with `bootloader` reached Fastboot. Switching to A cleared its success flag. Android restored the flag after completing startup.
- The revised image (12,091,392 bytes) selects `reboot=warm`, omits 126 partition log messages and delays network activation until the NCM carrier-up counter stabilizes. The initial partition log had consumed 4.94–7.56 seconds. The NAS selected the data interface twice during enumeration. The exact cause of the first TX stall remains open.

| Revised image, kernel time | RAM init | UDC bound | Dropbear start | USB access |
| --- | ---: | ---: | ---: | --- |
| From Fastboot | 13.772 s | 14.445 s | 16.626 s | NCM SSH and ACM shell |
| After warm restart | 13.809 s | 14.555 s | 16.797 s | NCM SSH and ACM enumeration |

Both boots established SSH without cycling the interface. The running `ram-setup` and `usb-debug` scripts matched the local files byte for byte. The second boot exposed `console-ramoops-0` (39,056 bytes) and `dmesg-ramoops-0` (41,257 bytes). The saved kernel log matched the preceding RAM init and UDC timestamps and ended with `reboot: Restarting system` at 62.963 s.

### Hardware observations

- The deferred probe list was empty. DWC3 reported high-speed operation and a configured UDC. Type-C reported `[sink]` and `[device]`. The NAS used `192.168.77.1/30` and the handset used `192.168.77.2/30`.
- All six WDC UFS LUNs appeared. `policy7` listed 3187200 kHz as the maximum. The watchdog reported `qcom_wdt`, inactive, with a 30-second timeout. PM8150B reported USB online and the five board thermistors returned 27.9–32.7 °C in one sample.
- QCA6390 registered `wlan0` with an all-zero MAC. The RAM helper read a valid address from `persist` using ext4 `ro,noload` and unmounted it. The [production checks](#wi-fi-station-discovery) cover live MAC application and association.
- Linux reserved `0xff800000–0xffffffff` for the 8 MiB ADSP RPC heap as `nomap non-reusable`. FastRPC workload validation remains pending.

## First production boot on Linux 7.3.8

On 2026-12-12 the K40 booted Arch Linux ARM from local UFS on slot B. The previous Android F2FS filesystem on shared `userdata` was overwritten. The last verified Android A boot preceded migration.

### Deployment

- The RAM shell identified `userdata` on `sda35` and `boot_b` on `sde37`. Android completed startup on A and restored its success flag. Root ADB confirmed the 32 MiB `dtbo_b` was zero. Fastboot reported `alioth`, A active, successful and bootable, B inactive and no snapshot update.
- Fastboot wrote the 10,498,048-byte production image to `boot_b`. The first 10,498,048 bytes read back from that partition after boot matched the local image.
- The 4 GiB root image expanded from Android sparse format matched the source byte for byte on the laptop. The bootloader refused the single 523,928,032-byte transfer despite advertising a 768 MiB limit. After restarting the bootloader, `fastboot -S 128M flash userdata userdata.sparse` returned success for four segments. Subsequent queries timed out. Resetting the handset's USB connection on the NAS restored Fastboot communication. The bootloader reported B active after the switch.

### Installed system

- USB NCM enumerated as `Redmi K40 Linux`. The NAS reached `192.168.77.2` with two replies to two pings. The existing SSH key logged into `7.3.8-alioth-production`. PID 1 was systemd, the system state was `running` and there were zero failed units.
- Btrfs UUID `11c93bdf-1a41-4c1e-948d-e2aaceba9b89` matched the image. All four subvolumes mounted read-write on `/dev/sda35` with Zstd level 1. The grow service finished at 7.650 s and Btrfs reported a device size of 106.30 GiB. The installed system populated its machine ID, SSH host key and WLAN link file.
- The NCM service, sshd and `multi-user.target` became active at 16.790 s, 17.586 s and 24.157 s respectively (monotonic time). Docker and iwd were active. The nonzero live `wlan0` address matched the generated link file. The watchdog reported active with a 30-second timeout.
- The journal reported a missing `pkcs8_key_parser` requested by `/usr/lib/modules-load.d/pkcs8.conf`. The production kernel has `CONFIG_PKCS8_PRIVATE_KEY_PARSER` disabled. The module loader reported success.

### Slot confirmation

On the first production boot, GPT showed B active with `retry=6 successful=0 unbootable=0`. Both `/proc/cmdline` and the live device tree's `/chosen/bootargs` lacked `androidboot.slot_suffix`. The read-only `--dry-run` refused confirmation.

The original production argument `alioth.root=PARTLABEL=userdata` contained the substring `root=`. A [Qualcomm ABL implementation](https://gitlab.com/Codeaurora/abl_tianocore_edk2/blob/797918c3bf59e2d65b4acb2acdfd6883a0605ee1/QcomModulePkg/Library/BootLib/UpdateCmdLine.c) skips adding the slot suffix when it finds that substring. Renaming the argument to `alioth.rootdev` in the image and initramfs restored the suffix on this handset.

On 2026-12-12 a separately authorized Fastboot update replaced the active `boot_b` image. The existing Btrfs installation supplied the root filesystem. The production modules matched those in the original root image byte for byte.

- The first 10,498,048 bytes of `boot_b` matched the new image. Both sources of live boot arguments contained `alioth.rootdev=PARTLABEL=userdata` and `androidboot.slot_suffix=_b`. The slot tool returned `_b` for `--print-active`.
- USB SSH accepted the original login key and the client verified the host key generated on first boot. All four Btrfs subvolumes mounted read-write. A temporary file on `@` passed write, `fsync` and readback. The live WLAN address matched the saved link file. systemd reported `running` with zero failed units.
- The dry run validated both GPT copies and proposed only the success and retry bits for `boot_b`. Manual confirmation synced the backup first, then the primary. Readback showed matching copies with B at `0x007f000000000000` (`active=1 retry=7 successful=1 unbootable=0`). A retained `0x0072000000000000`. A second dry run reported B already successful.

## Production P0 on Linux 7.3.8

On 2026-12-12 the installed system ran on B with the NAS supplying USB power and `wlan0` down. The handset clock was unsynchronized. Durations use monotonic time.

### CPU and thermal measurements

The workload pinned one integer loop per selected CPU. Sampling at 1 Hz covered `cpuinfo_cur_freq` for policies 0, 4 and 7, all 12 CPU TSENS zones, five board thermistors and the CPU cooling devices. The workload had stop limits of 85 °C on CPU sensors and 43 °C on board thermistors.

| Load | CPU7 median | Peak CPU temperature | Peak board temperature |
| --- | --- | --- | --- |
| CPU7 only, 20 s | 3.1872 GHz | 68.2 °C | 32.6 °C |
| Eight busy loops, 30 s | 2.8416 GHz | 81.0 °C | 37.8 °C |
| Eight loops targeting 25% duty each, 300 s with partial NCM overlap | 0.8448 GHz | 52.3 °C | 33.1 °C |

During the all-core run the other two policies reached 1.8048 and 2.4192 GHz. CPU cooling states stayed at zero. The hottest CPU sensor fell to 34.5 °C within 15 s of unloading. The USB input current limit read 500 mA. All-core battery current had a median of −1.241 A, indicating battery discharge under this load despite USB power.

### USB NCM under load

The first TCP connection from the handset to the NAS timed out. The NAS then opened a connection to the handset over the 480 Mbit/s USB link. Both ends sent repeating 64 KiB blocks and checked the received byte pattern for 180 s. The phone received 1,859,715,072 bytes (82.47 Mbit/s) and sent 1,078,460,416 bytes (47.82 Mbit/s). Peer counts matched. All 320 concurrent pings returned, with 24.870 ms mean and 123.815 ms maximum RTT. The phone reported zero RX/TX errors or drops. NAS TX drops rose from zero to three.

With a 25% target duty cycle per CPU, a 30 s sample of `/proc/stat` showed CPU0 at 100% busy during transfer and 30.54% in a later 30 s window after transfer. DWC3 interrupts ran on CPU0. The kernel logged `sched: DL replenish lagged too much` at 544.244 s uptime. Linux uses `printk_deferred_once` for this warning, so its count in the journal cannot measure recurrence within a boot.

### Normal restart after confirmation

After `systemctl reboot`, the NAS observed a 22.6 s gap between USB disconnect and the next Linux gadget enumeration. Restoring the NAS address and bringing up its USB interface restored key-based SSH. The host key matched, the boot ID changed, and systemd reported 20.407 s for kernel and userspace startup. The root UUID matched and a file synced to `/var/lib` before reboot passed byte comparison and was removed.

The running slot was `_b`. Both GPT copies passed validation. B retained `active=1 retry=7 successful=1 unbootable=0`, A retained `0x0072000000000000`, and the dry run reported B already successful. The watchdog was active with a 30 s timeout.

### USB NCM retest after restart

With the CPU workload stopped, another 75 s full-duplex transfer passed the same byte checks. The handset received 807,600,128 bytes (85.82 Mbit/s) and sent 498,008,064 bytes (52.92 Mbit/s). All 100 pings returned. NAS TX drops rose from zero to four. The handset again reported zero errors or drops. The scheduler warning did not recur during this run.

CPU0 was 100% busy over a 30 s transfer window. The `irq/174-dwc3` thread consumed 98.7% of one CPU, falling to 0.08% over a 12 s window after transfer. CPU0 then reported 0.33% busy. The NCM service reported zero restarts. systemd was running with zero failed units, the kernel journal had no error-level entries and all five Btrfs device error counters were zero.

### One-way USB traffic

Four 18 s TCP transfers ran in RX, TX, TX, RX order from the phone's perspective. Receivers verified the byte pattern and acknowledged the full byte count. Rates use phone-side elapsed time.

| Phone direction | Mbit/s | DWC3 IRQ thread, % of one CPU | NAS TX drop increase |
| --- | --- | --- | --- |
| Receive | 130.15 | 99.04 | 5 |
| Send | 127.10 | 99.41 | 0 |
| Send | 123.82 | 99.49 | 0 |
| Receive | 130.68 | 99.73 | 9 |

The phone's drop and error counters stayed flat in all four windows. High DWC3 CPU use occurred in both directions. The scheduler warning appeared again at 870.366 s on this boot. The NAS drop counter alone does not locate the cause.

### NCM interrupt processing

On 2026-12-13, the DWC3 controller was the sole member of its IOMMU group. On the same boot, switching only that group to DMA-FQ reduced the threaded IRQ cost and more than doubled single-direction TCP throughput. The phone used the 480 Mbit/s USB link to the NAS. Both receivers checked repeating 64 KiB blocks and peer byte counts.

| DWC3 policy | Window per direction | Phone RX / TX, Mbit/s | IRQ thread during RX / TX, % of one CPU | CPU0 busy during RX / TX, % |
| --- | --- | --- | --- | --- |
| DMA, CPU0 | 5 s | 126.51 / 126.39 | 99.86 / 98.84 | 100.00 / 99.78 |
| DMA-FQ, CPU0 | 5 s | 308.64 / 335.28 | 71.69 / 73.05 | 69.34 / 69.11 |
| DMA-FQ, CPU4 after reboot | 7 s | 310.38 / 334.63 | 67.19 / 68.10 | 0.14 / 1.29 |

Full-duplex traffic still occupied 92.73% of CPU0 over 35 s with batching alone. The [NCM service script](../tools/alioth-usb-ncm) now selects CPUs 4–6 after gadget binding. After a normal restart the [USB rule](../overlay/etc/udev/rules.d/80-alioth-usb.rules) applied DMA-FQ, DWC3 ran on CPU4 and UFS interrupts stayed on CPU0.

In a 40 s full-duplex retest, the phone received 839,188,480 bytes (166.74 Mbit/s) and sent 904,921,088 bytes (179.80 Mbit/s). CPU0 was 1.68% busy and CPU4 was 81.33% busy. The IRQ thread used 83.03% of one CPU by task accounting and accumulated zero ticks over a later five seconds at idle. Payloads and byte counts matched. Phone errors and drops stayed flat. NAS TX drops increased by 24. The scheduler warning appeared on the batching-only boot and was absent through this retest.

### Ten-minute mixed load

Eight integer workers targeted 40% duty per CPU for 600 s. The storage checks below overlapped part of this run. Across 600 samples the busiest CPU temperature sensor had a median of 43.4 °C and peaked at 62.8 °C. Board thermistors peaked at 36.1 °C. CPU cooling states stayed at zero. The maximum CPU reading fell to 33.3 °C after 20 s of recovery.

Aggregate CPU utilization was 41.36%. The battery reported 100% throughout with median current −196 mA. The watchdog countdown ranged from 15 to 29 s with 46 upward transitions, consistent with continued servicing. Forced expiry remains pending.

### Storage under CPU load

Read-only Btrfs scrub completed in 18 s. It covered 454,225,920 data bytes and 89,554,944 tree bytes. All error counters were zero and `no_csum` was 291. Direct reads of the first 4 GiB of `userdata` took 133.68 s (30.64 MiB/s). The SCSI `ioerr_cnt` for `sda` stayed at its initial value of 3 and `iotmo_cnt` read zero. Btrfs device statistics remained zero.

| Direct read workload | Total read | With CPU load, MiB/s | After CPU load, MiB/s |
| --- | ---: | ---: | ---: |
| One reader, 128 KiB blocks | 128 MiB | 27.30 | 27.67 |
| One reader, 1 MiB blocks | 256 MiB | 30.26 | 31.11 |
| Four readers, disjoint 1 MiB blocks | 512 MiB | 32.73 | 31.87 |

The controller reported two lanes, HS-G4 rate B and a 300 MHz devfreq sample under load. A repeat of the single-reader 1 MiB case after reboot returned 30.87 MiB/s. The throughput limit persisted across load, concurrency and reboot with strict IOMMU invalidation.

### UFS frequency comparison

One reader opened `userdata` (`/dev/sda35`) with `O_RDONLY | O_DIRECT` and read 1 MiB at a time. Each pass used the same offsets. Block statistics accounted for all requested bytes.

| Offset | Length | Default minimum 37.5 MHz, MiB/s | Temporary minimum 300 MHz, MiB/s |
| --- | ---: | ---: | ---: |
| 0 | 64 MiB | 30.68 | 31.42 |
| 8 GiB | 32 MiB | 31.58 | 31.47 |

With `simple_ondemand`, 25 of 26 samples showed 300 MHz and two HS-G4 rate B lanes. All 26 samples at the higher minimum showed the same state. After restoring the 37.5 MHz minimum, a later idle sample showed 37.5 MHz, HS-G1 and Hibern8. The SCSI error and timeout counters stayed at 3 and 0.

The WDC SDINFDK4-128G (revision 1270, UFS 3.1) reported `wb_cur_buf=0xc00`, matching the shared WriteBooster allocation. Automatic background operations were enabled. In three consecutive 16 MiB reads, `bkops_status` and `exception_event_status` went from `0x2/0x4` to `0/0` after the first pass. The next two passes still measured 29.18 and 29.85 MiB/s with both values zero at their boundaries. [Community comparisons](sources.md#ufs-and-media)

### UFS IOMMU batching

On 2026-12-13, a CPU7 reader issued 64 synchronous 512 KiB direct reads from the start of `userdata`. The UFS monitor counted all 65,536 sectors. In Linux 7.3.8, `ufshcd_compl_one_cqe()` records completion before `ufshcd_release_scsi_cmd()` unmaps the DMA buffers. The monitor therefore excludes this part of the interrupt handler.

| UFS IOMMU mode | Elapsed | UFS read busy | Median read latency | Throughput |
| --- | ---: | ---: | ---: | ---: |
| DMA | 1,075.9 ms | 47.0 ms | 16.54 ms | 29.74 MiB/s |
| DMA-FQ | 269.1 ms | 56.8 ms | 4.01 ms | 118.90 MiB/s |

Only `1d84000.ufshc` belonged to the group. Switching it to batched IOTLB invalidation reduced host-side time. The [udev rule](../overlay/etc/udev/rules.d/80-alioth-ufs.rules) reapplied `DMA-FQ` on a normal B-slot reboot. The USB controller reported `DMA`. The controller used `simple_ondemand` with a 37.5 MHz minimum. [Policy and rollback](../../../docs/production.md#storage-migration-and-recovery)

| Direct read workload | Total read | Strict baseline, MiB/s | After reboot with DMA-FQ, MiB/s |
| --- | ---: | ---: | ---: |
| One reader, 128 KiB blocks | 128 MiB | 27.67 | 71.85 |
| One reader, 1 MiB blocks | 256 MiB | 31.11 | 179.20 and 182.65 |
| Four readers, disjoint 1 MiB blocks | 512 MiB | 31.87 | 192.68 |

Reading the first 4 GiB in 1 MiB blocks took 25.55 s (160.29 MiB/s). The earlier 133.68 s run included concurrent CPU load. The SCSI error count stayed at 3 and timeouts stayed at zero during the retest. All Btrfs device error counters read zero. Write performance remains unmeasured.

### UFS active frequency

With DMA-FQ enabled on 2026-12-13, the Qualcomm `simple_ondemand` policy could leave synchronous reads at HS-G1. Linux 7.3.8 samples UFS busy time every 60 ms with a 70% upshift threshold. In a G1 run, the UFS monitor averaged 759 µs per 128 KiB request while median end-to-end latency was 1.618 ms.

A CPU7 reader repeated the same read-only direct workloads on `userdata` in six passes. Before each pass, the maximum was briefly lowered to 37.5 MHz, then restored to 300 MHz before applying the selected minimum. The table shows MiB/s in run order for each policy. The 128 and 512 KiB workloads each read 128 MiB, followed by 256 MiB in 1 MiB blocks.

| Minimum | 128 KiB | 512 KiB | 1 MiB |
| --- | --- | --- | --- |
| 37.5 MHz | 81.45, 128.14, 66.38 | 122.06, 149.83, 86.05 | 164.87, 185.64, 181.03 |
| 300 MHz | 127.91, 128.42, 127.13 | 148.38, 149.01, 149.40 | 178.33, 185.22, 188.01 |

The last 37.5 MHz pass stayed in G1 through the first two workloads. Every 1 MiB workload finished at G4. A separate trial adding an average UFS-to-DDR request of 2,915,200 or 8,388,608 kB/s showed no sustained advantage over repeated control reads. The temporary module was unloaded and removed before reboot.

After reboot, the [UFS rule](../overlay/etc/udev/rules.d/80-alioth-ufs.rules) applied the 300 MHz minimum. Unpinned 128 KiB reads measured 89.79 and 100.34 MiB/s. Reading the first 4 GiB in 1 MiB blocks took 25.10 s (163.21 MiB/s), close to the previous 160.29 MiB/s. The SCSI error and timeout counters stayed at 3 and 0, and all Btrfs device error counters were zero. The idle controller reached runtime suspend and Hibern8 with clock gating enabled. After a second reboot, the first CPU7 pass measured 83.82, 127.46 and 164.55 MiB/s respectively at G4. The active power cost and sustained write throughput remain unmeasured.

## Production interface checks

- **WLAN** — QCA6390 negotiated PCIe 5.0 GT/s ×1. The live address matched the saved MAC and `iw` reported power saving off while disconnected. The firmware directory contained only `board.bin` among the board files. The installed system had no iwd PSK profile.
- **Adreno** — The MSM driver exposed `renderD128` with `separate_gpu_kms=Y`. The first `DRM_IOCTL_MSM_GET_PARAM` returned `ENXIO`. The kernel reported SQE version 0x093 against a minimum of 0x095. The installed GMU and signed ZAP matched the selected files. After the authorized SQE update and normal reboot, the installed file matched upstream 0x112 byte for byte. The same DRM query returned GPU ID 650, chip ID `0x06050002` and a 670 MHz maximum. The kernel loaded GMU v2.1.8 and runtime PM reached `suspended`.
- **Venus** — The decoder enumerated H.264, VP8, VP9, HEVC and MPEG-2 input. After selecting 3840×2160 HEVC, the decoder initially advertised NV12 and Q08C. Requesting DMABUF input slots initialized the HEVC session and added P010. `TRY_FMT` then returned P010 at 3840×2176. The encoder offered NV12 input and H.264, VP8 and HEVC output.
- **ADSP and CDSP** — Both remote processors reported `running`, each advertised FastRPC over GLINK, and `/dev/fastrpc-adsp`, `/dev/fastrpc-cdsp` and `/dev/fastrpc-cdsp-secure` appeared. Linux assigned the 8 MiB non-reusable ADSP heap at `0xff800000–0xffffffff` and warned about the DMA range. On 7.3.8, `fastrpc_rpmsg_probe` attaches reserved memory before setting the 32-bit DMA mask.

The SQE update required one file in `/usr/lib/firmware/qcom/`. Following the restart, the boot ID changed, SSH accepted the existing key, B retained `retry=7 successful=1` and the Btrfs UUID matched. Both DSPs were running. The kernel journal had no error-level messages and systemd had zero failed units.

## P1 workloads on Linux 7.3.8

On 2026-12-12 the installed system ran the following checks over USB SSH. Temporary test programs and graphics packages ran from tmpfs.

### Wi-Fi station discovery

With the original configuration, iwd 3.12 logged `Cannot assign requested address` while bringing up the interface. Networkd subsequently reported the link up and a direct `iw` scan worked, but `iwctl` listed no station. After restoring the managed interface and setting `DefaultInterface=ath11k_pci`, restarting iwd preserved the interface index and the provisioned MAC. The persistent configuration matched the [board overlay](../overlay/etc/iwd/main.conf). An iwd scan found 2.4 and 5 GHz access points.

- **Association** — Interactive `iwctl` passphrase entry aborted before authentication. With a root-only iwd profile, the station joined a WPA2-Personal network at 5200 MHz. `iw` reported 80 MHz HE with two spatial streams. Networkd acquired an IPv4 lease and default route. DNS queries used `wlan0` and timesyncd synchronized the system clock.
- **Reconnect** — Switching the device off through iwd removed the association and IPv4 default route. Switching it on restored both automatically on the same frequency. The live MAC matched the provisioned address and power saving was off before and after the cycle. USB SSH stayed available.
- **Persistent profile** — With a root-owned mode `0600` profile and autoconnect enabled, restarting iwd alone brought the station online at 5280 MHz. DHCP, uncached DNS, time synchronization and SSH via the NAS LAN were available. After a normal reboot, the station rejoined at 5280 MHz, acquired an IPv6 default route on `wlan0` and accepted direct SSH.
- **Traffic** — Before and after reconnect, all ten gateway probes succeeded, HTTPS to `archlinux.org` returned HTTP 200 and an SSH session to the wireless address echoed 4 MiB byte for byte. The NAS used its Ethernet interface to reach the handset, and the client verified the existing SSH host key. The laptop's initial connection to the private IPv4 address closed before login.
- **Direct SSH** — The laptop later authenticated directly to the handset's public IPv6 address on TCP 22233 using ML-DSA-44 + Ed25519. The NAS updated the wildcard AAAA record using the shared /64 prefix and the handset's interface identifier. The handset also accepted USB SSH from the NAS on 22233. These port and firewall settings apply to this deployment.
- **Repository access** — The configured Arch Linux ARM mirror served the full `aarch64/core/core.db` request after reconnect. HTTPS to the separate `archlinuxarm.org` website timed out on both the phone and the NAS.

### Wi-Fi receive steering

The operator found CPUs 4–6 the most efficient placement in follow-up testing. The [production helper](../tools/alioth-wlan-rx) uses these cores for dedicated data IRQs and RPS (`0x70`). The measurements below predate WLAN RPS support on the installed kernel.

With DMA-FQ held constant, splitting the IRQs across CPUs 4–6 raised ten-stream LAN receive throughput from 291.0 to 394.4 Mbit/s and send throughput from 281.2 to 543.4 Mbit/s. CPU0 softirq time during receive fell from 99.5% to 6.1%. CPU5 still spent 98.3% in softirq processing.

#### Wi-Fi download baseline

The operator reported 4.07 MB/s on the K40 and 34.88 MB/s on the NAS with ten concurrent downloads from the same Tsinghua mirror node. On `7.3.8-alioth-production`, Wi-Fi negotiated 1200.9 Mbit/s with power saving off. Wi-Fi interrupts landed on CPU0, which spent 100% of its time in softirq processing while the other cores were nearly idle. Pinning the downloader to a performance core yielded 38.72 Mbit/s with CPU0 still saturated.

On 2026-12-13 each handset retest used ten parallel HTTPS requests bound to `wlan0` for consecutive 8 MiB ranges starting at byte zero of `mirrors.tuna.tsinghua.edu.cn/archlinux/iso/latest/archlinux-x86_64.iso` at `101.6.15.130`. All returned HTTP 206 with the requested byte count. Rates use 80 MiB divided by wall time including connection setup. The interface stayed at 5200 MHz and reported 1200.9 Mbit/s RX after each run. It exposed only `tx-0`, so these runs isolate IRQ placement.

| Run order | IRQ placement | MiB/s | CPU0 / CPU4 / CPU5 softirq (%) | RX drops |
| --- | --- | ---: | ---: | ---: |
| 1 | Default | 3.94 | 95.3 / 0 / 0 | 0 |
| 2 | Round-robin over active vectors | 4.03 | 0.3 / 95.7 / 0 | 0 |
| 3 | Round-robin over active vectors | 4.03 | 0.2 / 95.4 / 0 | 2 |
| 4 | Default restored | 3.89 | 95.5 / 0 / 0 | 1 |
| 5 | Split by hardware vector | 4.88 | 0.5 / 47.5 / 90.7 | 3 |
| 6 | Split by hardware vector | 4.88 | 0.6 / 48.9 / 92.1 | 0 |
| 7 | Revised [helper](../tools/alioth-wlan-rx) | 4.79 | 0.8 / 46.3 / 90.9 | 2 |

Skipping unused MSI vector 17 placed both group 0 (vector 14, IRQ 199) and group 7 (vector 21, IRQ 206) on CPU4. Preserving the gap moved vector 21 to CPU5 and vector 22 to CPU6. In run 7 the respective IRQ counts on CPUs 4, 5 and 6 rose by 2512, 900 and 153. CPU5 remained heavily loaded. RX errors stayed flat. All ten requested and effective IRQ affinities returned to `0-7`. [Receive steering](../server-hardware.md#receive-steering)

#### Wi-Fi DMA batching

On 2026-12-13–14, the installed `7.3.8-alioth-production` kernel exposed no WLAN RPS controls. The QCA6390 negotiated PCIe 5 GT/s ×1, with ath11k `crypto_mode=0` and `frame_mode=1`. IOMMU group 6 contained only the root port (`0000:00:00.0`, `17cb:010b`) and WLAN endpoint (`0000:01:00.0`, `17cb:1101`). On the same boot, switching that group from `DMA` to `DMA-FQ` allowed comparison with the [same download workload](#wi-fi-download-baseline). The last two runs doubled each of the ten ranges to 16 MiB. All requests returned the expected byte counts and HTTP 206.

| Payload | Group mode | Data IRQs | MiB/s | CPU0 / CPU4 / CPU5 softirq (%) | RX drops |
| --- | --- | --- | ---: | ---: | ---: |
| 80 MiB | DMA | Default | 3.95 | 94.4 / 0 / 0 | 0 |
| 80 MiB | DMA | Split | 4.78 | 0.7 / 41.1 / 88.1 | 1 |
| 80 MiB | DMA-FQ | Default | 13.20 | 52.2 / 0 / 0.2 | 2 |
| 80 MiB | DMA-FQ | Split | 15.35 | 1.5 / 4.0 / 40.3 | 0 |
| 80 MiB | DMA-FQ | Split | 17.60 | 2.0 / 4.1 / 38.3 | 0 |
| 80 MiB | DMA-FQ | Default | 17.29 | 67.6 / 0 / 0 | 0 |
| 160 MiB | DMA-FQ | Split | 27.90 | 1.6 / 6.5 / 60.6 | 0 |
| 160 MiB | DMA-FQ | Default | 21.21 | 78.8 / 0 / 0.1 | 1 |

The first run ended at an RX link rate of 960.7 Mbit/s and the others at 1200.9 Mbit/s. All used 5200 MHz with power saving off. RX errors did not increase. The kernel log already contained one transmit queue flush failure before testing. No further matching errors or SMMU faults appeared during the comparison. The [helper](../tools/alioth-wlan-rx) ran with batching already active in the 160 MiB split run. All ten IRQs returned to their initial requested and effective masks of `0-7` after the comparison.

#### Wi-Fi LAN throughput

On 2026-12-14, the NAS used gigabit full-duplex Ethernet (MTU 1480) and the K40 used `wlan0` (MTU 1500) on the same IPv4 subnet. The operator reported a distance of 10 cm from the router. The handset retained DMA-FQ with no RPS controls. Each endpoint ran Python TCP sockets with 256 KiB buffers in userspace, one thread per stream and no file I/O. Each sender ran for eight seconds. Throughput uses verified payload bytes and handset wall time including the final drain and byte-count exchange. Each case ran once.

| K40 direction | Streams | Default IRQs (Mbit/s) | Split IRQs (Mbit/s) | CPU0 softirq, default (%) | CPU4 / CPU5 softirq, split (%) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Receive | 1 | 478.6 | 538.5 | 99.6 | 0.5 / 99.0 |
| Receive | 10 | 291.0 | 394.4 | 99.5 | 6.1 / 98.3 |
| Send | 1 | 676.0 | 732.6 | 83.7 | 22.4 / 0.1 |
| Send | 10 | 281.2 | 543.4 | 99.5 | 66.9 / 99.9 |

All eight samples ended at 1200.9 Mbit/s in both directions. During the split ten-stream receive run, CPU5 recorded 4,571 `NET_RX` events and CPU6 recorded one. These counters measure softirq activity and cannot establish packet counts per hardware ring. The two receive runs with split IRQs had no handset RX drops. The NAS interface RX drop counter rose by 21 over the measurement window. Neither endpoint recorded interface errors. The temporary listeners and firewall exception were removed and all ten IRQ affinities returned to `0-7`.

### Server userspace

On the installed Arch Linux ARM system, removing redundant networking, editor and initramfs packages and their unused dependencies freed 49.41 MiB. Pacman reported 155 installed packages, no orphans and a clean dependency database. Systemd reported `running` with zero failed units.

Docker Engine 29.10.1 used overlayfs and cgroup v2. The daemon pulled the ARM64 OpenList v4.2.9 image through a NAS proxy. Compose 5.8.1 ran it as UID 1001 on the default bridge with a read-only container filesystem, a writable Btrfs bind mount and a loopback-only published port. Container DNS and direct HTTPS egress worked. The web UI returned HTTP 200 over an SSH tunnel. An authenticated listing of a temporary cloud mount succeeded before and after a container restart. Guest access returned 401. After removal, both the API and SQLite reported zero configured mounts. Docker, OpenList and Caddy started automatically after a normal reboot. The public HTTPS endpoint returned 200.

### Compressed swap

The handset had 6.7 GiB available and zero swap used before the online resize from 2 to 4 GiB. The first reset returned `EBUSY`. After recreating the idle device, `zram-generator` 1.2.1-1 activated `dev-zram0.swap` under `swap.target`. Sysfs reported 4,294,967,296 bytes and Zstd. `swapon` showed priority 100 and zero swap used. Systemd reported `running` with zero failed units. Docker, OpenList and Caddy stayed up.

Live settings were `vm.swappiness=133` and `vm.page-cluster=0`. The kernel defaults for `watermark_boost_factor` and `watermark_scale_factor` were restored to 15000 and 10. After reboot, 4 GiB of Zstd swap activated at priority 100 with the configured swappiness and page cluster. Behavior under memory pressure remains unverified.

### HTTPS

The handset generated an independent P-384 key and obtained a Let's Encrypt wildcard certificate using DNS-01. The NAS published the temporary TXT challenge. Caddy 2.11.7 loaded the handset certificate and key through systemd credentials. External TLS 1.3 checks verified both wildcard hostnames and confirmed distinct public keys. These settings belong to the installed system.

Caddy proxies the OpenList hostname to the loopback-only container port. The public HTML and JavaScript returned 200 over HTTPS. Guest directory listing returned 401 and two other wildcard hostnames returned 404. The initial admin credentials had become stale, so authenticated web access remains unverified. The reload command lacked `CREDENTIALS_DIRECTORY` in its environment. Using the absolute credential paths under `/run/credentials/caddy.service/` allowed the configuration to reload without restarting Caddy.

### Adreno rendering

Fifteen Arch Linux ARM packages passed signature verification against the distribution keyring. A GBM/EGL context on `renderD128` reported `FD650`, OpenGL ES 3.2 and Mesa 26.3.1. A fragment shader generated a phase-dependent RGBA pattern in 16 offscreen 256×256 frames. Readback matched all 1,048,576 pixels. Runtime PM returned to `suspended` after close.

### Venus and DMA-BUF

- **Decode** — A six-frame 3840×2160 HEVC Main 10 clip triggered a V4L2 source-change event. The decoder returned P010 at 3840×2176 with a 7,680-byte stride. All 12 sampled 10-bit luma values matched the generated pattern.
- **Encode** — Six NV12 frames per run produced H.264 High at 1920×1080 and HEVC Main at 3840×2160. Without a crop selection, the encoded heights were 1088 and 2176. With `VIDIOC_S_SELECTION` on the encoder input, FFprobe confirmed the intended visible dimensions. FFmpeg on the laptop decoded both streams and the six frame means followed the input luma ramp.
- **Buffer exchange** — The decoder exported six P010 capture buffers with `VIDIOC_EXPBUF`. Adreno imported the luma planes as R16 via EGL, downsampled them and wrote a linear R8 allocation laid out as 1920×1088 NV12 with neutral chroma. After `glFinish`, the encoder imported the six GBM buffers through `V4L2_MEMORY_DMABUF` and produced 1920×1080 H.264. The laptop decoded all six frames. Maximum absolute error across 12 sampled luma values was two 8-bit levels. This sequential grayscale run leaves chroma conversion, HDR tone mapping and sustained concurrent throughput open.

Two faults limit acceptance. During the initial 1280×720 H.264 run the harness received six packets, waited for another and issued `V4L2_ENC_CMD_STOP`. The drain timed out. An SMMU translation fault on Venus SID `0x2100` and a firmware exception appeared at 822.67 s. HFI recovered at 825.80 s. Later runs stopped after six packets and used `STREAMOFF`. The drain failure needs separate investigation.

Both 4K HEVC encode runs reported a 366 MHz clock request that rounded to 507 MHz, above the 444 MHz maximum in the SM8250 Venus OPP table. The kernel returned `-ERANGE`. The subsequent grayscale pipeline added no kernel warnings during its run.

### FastRPC

Separate `FASTRPC_IOCTL_GET_DSP_INFO` calls on `/dev/fastrpc-adsp` and `/dev/fastrpc-cdsp` returned distinct capability data. Attribute 6 returned 52326 and 36710 respectively. Linux caches the capability array after the initial query per channel. Both remote processors remained running. Signed ADSP and unsigned CDSP application workloads and restart behavior remain pending.

## Production #4: kernel placement and RTC (2026-12-20)

The slot B update from `7.3.8-alioth-production` #3 to #4 passed byte-for-byte readback (10,510,336 bytes). All 53 installed modules matched the staged files. After the restart, both boot slots still reported `successful=1`, `unbootable=0`; B remained active with seven retries. The root was `/dev/sda35[/@]`, mounted read-write.

- **Placement:** #3 requested +2 MiB in the Android header but `/proc/iomem` showed `Kernel code` at `0xa0080000`. With the +512 KiB wrapper and 1.5 MiB branch, #4 reported `a0200000-a0ffffff` and no kernel misalignment warning.
- **Time:** The restore service used the #3 sample and set UTC to `11:29:43` at 14.402 s. It finished at 15.405 s, before timesyncd started. First NTP sync completed at 25.875 s. At 19:34:36 local, `timedatectl` showed both UTC and RTC at `11:34:36`; `raw_seconds` was `9929495`, while `since_epoch` and `date +%s` both returned `1797766476`. This was a network-connected restart, not a sustained offline or battery-loss test.
- **Services:** SSH and WLAN returned. At five minutes systemd reported no failed units, all five Docker containers were running, and the four local application endpoints returned HTTP 200. The unrelated `pkcs8_key_parser` module lookup failure remains in the boot journal.

## Linux 7.4.0 production boot

On 2026-12-24, the handset upgraded from `7.3.8-alioth-production` #6 to `7.4.0-alioth-production` #4. The separately authorized in-place update of active `boot_b` passed byte-for-byte readback (10,645,504 bytes). All 55 modules and their indices matched staging. The earlier module tree remains installed. B retained seven retries and its successful flag. The Btrfs root mounted read-write at `/dev/sda35[/@]`.

- **Startup** — systemd reported `running`, zero failed units and no journal entries at error priority or higher during the first three minutes. The PKCS#8 parser loaded and `kernel.sysrq` was 16. Both networkd rules matched without interface-name warnings.
- **Power and connectivity** — PCIe warned about missing `vdda` and `vddpe-3v3`. The controller bound, WLAN negotiated 5 GT/s and SSH returned over Wi-Fi with the existing MTU of 1480. PMIC Type-C reported a dummy `vdd-vbus` supply and bound in sink/device mode. USB NCM had its static address with no carrier. No host was attached.
- **Battery** — PM8150B logged `fuel gauge history unavailable: -34`. Both `charge_full` and `cycle_count` returned no data. Design capacity, live voltage, temperature and state of charge remained readable. The previous boot had no history warning. Linux 7.4 checks the complete cell range against the NVMEM provider size. Check the SDAM address window for the 19-byte cell at offset `0x80`.
- **Accelerators** — Adreno bound and exposed `renderD128` despite dummy `vdd` and `vddcx` supplies. Venus registered encoder and decoder nodes. ADSP and CDSP were running with FastRPC nodes. The ADSP DMA warning recurred with the same 8 MiB allocation ending at `0xffffffff`. Workloads and power transitions remain unverified on this release.
- **Storage** — UFS skipped one clock scaling request while scaling was suspended. No I/O errors appeared during the observed boot.

## Remaining follow-ups

1. Verify cold-start and delayed USB attachment, adapter removal and restoration, clean power-off and watchdog reset. Measure longer thermal and battery behavior on the intended production supply.
2. Investigate NAS TX drops and check scheduler latency under longer mixed USB and CPU loads.
3. Repeat direct SSH after an IPv6 prefix change and check PCIe ASPM during sustained Wi-Fi traffic.
4. Investigate Venus drain faults and 4K HEVC clock errors before sustained media runs. Check chroma, color metadata, HDR-to-SDR conversion and synchronization during pipelined operation.
5. Verify native application calls on the required DSP process domains, IOMMU assignment and restart behavior. [P1 acceptance](../../../docs/testing.md#functional-hardware)
