# Target Redmi K40 unit hardware capture

Hardware inventory and first mainline bring-up record for the sole target Redmi K40 (`alioth`) handset, captured via the NAS host on 2026-12-09. [Hardware inventory](hardware.md) · [Stock vendor evidence](vendor.md)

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
| `slot-b` metadata | `successful: yes`, `unbootable: yes`, `retry-count: 6` | Initial pre-flash state; slot B now holds `7.3.7-alioth-bringup` (`boot_b`) with `dtbo_b` erased |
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

## Remaining follow-ups

1. **Remote slot-B verification of new build**: Verify `cpu7` reaches `3187200` kHz (`cpu7_opp22`), verify `dr_mode = "peripheral"` VBUS gadget attach, verify `ramoops@b0000000` (`max-reason = <5>`, `LOG_BUF_SHIFT=18`) binding and warm-reset retention, and verify reading `/wlan_mac.bin` from read-only `persist` (`CONFIG_EXT4_FS=y`).
2. **Wi-Fi and accelerators**: Validate `wlan0` 5 GHz association with provisioned MAC, and validate GPU (`adreno`), VPU (`venus`), and DSP (`adsp`/`cdsp`) separately. [Accelerator acceptance](../acceleration.md#first-hardware-checks)
