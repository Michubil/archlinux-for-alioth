# Alioth vendor device tree and firmware

Evidence comes from MiCode Android R and China HyperOS `OS1.0.3.0.TKHCNXM`. MiCode pairs `alioth-sm8250-overlay.dtbo` with Kona base revisions `0x10000`, `0x20000` and `0x20001`, all SoC ID 356. The overlay `<44 0>` includes Alioth, common Xiaomi, pinctrl, camera and audio board data. [Source revisions](sources.md#source-revisions)

## Board wiring

| Subsystem | Vendor evidence |
| --- | --- |
| UFS | `xiaomi-sm8250-common.dtsi` wires controller VCC/VCCQ/VCCQ2 to PM8150 L17/L6/S4 and PHY to L5/L9. Alioth adds private HS-G4 timing data. |
| WLAN / Bluetooth | CNSS2 selects PCIe0 and TLMM20. Alioth votes PM8150 S6 for digital and always-on power. Bluetooth uses QUP SE6. The WLAN `smmu_iova_ipa` address describes IOVA space. |
| Charging and pack | Alioth enables PM8150B SMB5 and Gen4, plus BQ25970 on QUP SE15 at `0x66` with TLMM68 interrupt. The primary SMB1390 is disabled. Enabled profiles are FMT/GY 4520 mAh and the board describes DS28E16. The separate Sun 5000 mAh profile is source inventory. |
| USB and temperature | Primary DWC3 `a600000` is USB2-only. Alioth adds connector, charger, XO, PA and Wi-Fi ADC-TM inputs. FSA4480 is on SE15 at `0x42`. |
| Keys and optional peripherals | Volume Up uses PM8150 GPIO6 active-low. The display uses TLMM12 reset and L11 VCI. FocalTech, CS35L41, alternate fingerprint and wireless power nodes remain evidence for identified variants. |

## Reserved memory in the vendor source

| Region | Address | Length |
| --- | --- | --- |
| Hypervisor | `0x80000000` | `0x00600000` |
| XBL/AOP | `0x80600000` | `0x00260000` |
| RPMh command DB | `0x80860000` | `0x00020000` |
| Stock XBL/UEFI log | `0x80880000` | `0x00014000` |
| SMEM | `0x80900000` | `0x00200000` |
| GPU secure image | `0x8681a000` | `0x00002000` |
| VPU | `0x86e00000` | `0x00500000` |
| CDSP | `0x87800000` | `0x01400000` |
| SLPI | `0x88c00000` | `0x02f00000` |
| ADSP | `0x8bb00000` | `0x02500000` |
| Secure processor and CDSP secure heap | `0x8e000000`, `0x8e100000` | `0x00100000`, `0x04600000` |
| Continuous splash | `0x9c000000` | `0x02300000` |
| Display dump | `0xb0400000` | `0x01000000` |

Use decoded `reg` tuples even when a stock node's name has a different unit address. The merged stock FDT leaves `/memory/reg` zeroed and omits Ramoops. The target’s live Android FDT confirms 22 fixed reservations. The [Alioth DTS](../dts/sm8250-xiaomi-alioth.dts) adds a 1 MiB Ramoops reservation at `0xb0000000`. Mainline `/proc/iomem` confirmed the reservation. Driver binding and warm-reset retention await verification. [Target memory inventory](target-unit.md#live-reserved-memory-node-inventory) · [Community DTS reference](https://github.com/xmkxabc/steamosforalioth/blob/febf41c9c6fccad3f348bd224c47aad93f324709/external-and-mods/kernel-sm8250/dts/sm8250-xiaomi-alioth.dts)

## Android boot image and board selection

| Image | Decoded stock observations |
| --- | --- |
| `boot.img` | v3, 4096-byte alignment, 50,579,472-byte raw ARM64 Image (`4.19.157-perf-g92c089fc2d37`), 19,851,478-byte gzip ramdisk, empty command line. AVB reports 70,438,912 bytes before the footer and a 134,217,728-byte padded image. |
| `vendor_boot.img` | v3, 4096-byte pages, kernel/ramdisk/tags/DTB fields `0x8000`, `0x01000000`, `0x100`, `0x01f00000`. The 2,238-byte gzip ramdisk contains `first_stage_ramdisk/fstab.qcom`. The 1,613,832-byte DTB section contains three Kona base trees and an RTIC record. Fastboot and recovery copies match byte for byte. The padded image is 100,663,296 bytes. |
| `dtbo.img` | v0 DT table, 4096-byte pages, 29 entries, padded to 33,554,432 bytes. Entry 7 carries Alioth `<44 0>` in its FDT root, with zeroed table ID/revision/custom fields. |
| `vbmeta.img` | Top-level AVB uses `SHA256_RSA2048` with flags zero, chains `vbmeta_system` and covers `boot`, `dtbo` and `vendor_boot`. |
| `abl.elf` and `persist.img` | The archive contains ABL ELF and a stock ext4 persist image with sensor registry data. The distribution image has no top-level `/wlan`. The [target capture](target-unit.md#rooted-slot-a-captures-adb-shell-su) locates the factory MAC in `/wlan_mac.bin` on the handset’s `persist` partition. |

The v2.1 merged tree retains base selector `<356 0x20001>` and root board ID `<0 0>`. The overlay selector is separate from its fragment operations. Its merged nodes confirm the charger, gauge, BQ25970, FSA4480, disabled SMB1390 and FMT/GY profiles. LineageOS uses v3 for virtual A/B and v2 on its other branch. The first successful Alioth bring-up used header v0. [Source register](sources.md#source-revisions) · [First-boot format](../../../docs/bringup.md#boot-chain-and-image-format)

### Retained local evidence

The local `sources/reference/firmware/stock/` directory holds `boot.img`, `vendor_boot.img`, `dtbo.img`, `abl.elf`, `persist.img`, `vbmeta.img`, `partition.xml` and `NON-HLOS.bin`. It also contains unpacked `boot/{kernel,ramdisk}`, `dtbo/07.{dtbo,dts}` and `vendor-boot/kona-0{,-alioth}.dtb` with the merged DTS. Firmware extracts live in `modem-reference/image/` and `vendor-firmware/` under that directory.

## Firmware provenance

| Consumer | Reference and selection |
| --- | --- |
| QCA6390 | `NON-HLOS.bin` supplies `amss20.bin`, `m3.bin` and the country BDFs. MiCode selects `bd_k11a.elf`, `bd_k11agl.elf` or `bd_k11ain.elf` by SKU. The inspected upstream API 2 file has generic IDs 255 and 4 and two named Xiaomi Pad 5 Pro variants. |
| Adreno | The manifest selects linux-firmware SQE 0x112 and GMU. The stock SQE is 0x093 and fails the Linux 7.3.8 minimum of 0x095. The stock GMU matches upstream byte for byte. The 13,964-byte stock ZAP ELF differs from the upstream SM8250 ZAP and is the file selected by the board manifest. |
| Venus | Stock `venus.mdt` and segments report `VIDEO.VPU.1.0-00099-PROD-1`. The inspected upstream `vpu20_p4.mbn` reports `VIDEO.VPU.1.0-00119-PROD-2`. Venus uses the board's firmware-name selection with PAS ID 9. |
| ADSP/CDSP/SLPI | Stock `NON-HLOS.bin` supplies MDT and split images for PAS IDs 1, 18 and 12. Stock versions are `ADSP.HT.5.3-00589-SM8250-1`, `CDSP.HT.2.3-00584-SM8250-1.418756.2.440287.1` and `SLPI.HY.3.0-00253-SM8250AZL-1`. The project stages ADSP and CDSP. |

The retained WLAN firmware reports `WLAN.HST.1.0.1.r1-01134-QCAHSTSWPL_SILICONZ-1.586138.2.619465.3`. The first mainline boot registered `wlan0` with an all-zero MAC. Confirm the board file selected at runtime and verify accelerator PAS startup separately. Keep extracted firmware under ignored `sources/reference/firmware/`. [WLAN manifest](../firmware/qca6390-k11a.files) · [Accelerator manifest](../firmware/k11a-acceleration.files)
