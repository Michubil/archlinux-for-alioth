# Alioth research sources

[device.conf](../device.conf) pins the Linux Stable release and commit used by both profiles. Vendor and community revisions provide board and firmware evidence.

## Source revisions

### Upstream and vendor

| Source | Revision and local working location | Role |
| --- | --- | --- |
| [Linux Stable](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/) | `sources/linux/` at `KERNEL_TAG` | Formal source, DT bindings, drivers and Kconfig. `arch/arm64/boot/dts/qcom/sm8250.dtsi` provides the SoC baseline. |
| [MiCode kernel](https://github.com/MiCode/Xiaomi_Kernel_OpenSource/tree/2fdca387269615872d4ff798e8da7d33345c1338) | `alioth-r-oss`, commit `2fdca387269615872d4ff798e8da7d33345c1338`; `sources/reference/micode-linux/` | Xiaomi Android R kernel, Linux 4.19.113. `arch/arm64/configs/vendor/alioth_user_defconfig` and vendor drivers document the original interfaces. |
| [MiCode device tree](https://github.com/MiCode/kernel_devicetree/tree/e9e9c91d27f4e0a4a32e30c43d7a04f13aafb7f8/qcom) | `alioth-r-oss`, commit `e9e9c91d27f4e0a4a32e30c43d7a04f13aafb7f8`; `sources/reference/micode-devicetree/` | `qcom/Makefile`, `alioth-sm8250-overlay.dts` and its includes identify the board layering. The `qcom/` copy is the one referenced by the Makefile. |
| [Xiaomi HyperOS fastboot archive](https://cdnorg.d.miui.com/OS1.0.3.0.TKHCNXM/alioth_images_OS1.0.3.0.TKHCNXM_20240201.0000.00_13.0_cn_6d1ee9d6df.tgz) | Redmi K40 China `OS1.0.3.0.TKHCNXM`, Android 13, 2024-02-01. Full 5,867,997,574-byte archive in `sources/reference/firmware/`. | Stock images and firmware. [Download index](https://xmfirmwareupdater.com/hyperos/alioth/stable/OS1.0.3.0.TKHCNXM/) |
| [Xiaomi HyperOS recovery archive](https://cdnorg.d.miui.com/OS1.0.3.0.TKHCNXM/miui_ALIOTH_OS1.0.3.0.TKHCNXM_eab81b6bf0_13.0.zip) | Same release identifier, `payload.bin` version 2, manifest and selected partition data retrieved by byte range | Independent stock `vendor_boot` and Adreno firmware source. The [AOSP OTA payload schema](https://android.googlesource.com/platform/system/update_engine/+/refs/heads/main/update_metadata.proto) defines manifest and extent interpretation. |
| [linux-firmware](https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git/) | `main`, commit `f567178d07c4873df35be4c7ae6bf2f3d289e860`; `sources/reference/linux-firmware/` | `WHENCE` and file tree establish upstream names, paths and distribution terms. |

### Community ports

| Source | Revision and local working location | Role |
| --- | --- | --- |
| [postmarketOS pmaports](https://gitlab.postmarketos.org/postmarketOS/pmaports) | `main`, commit `d333f0a2587a858c712aee5b7cba8d00dfe2afe8`; `sources/reference/pmaports/` | `device/testing/linux-postmarketos-qcom-sm8250/APKBUILD` identifies the kernel revision and package config. |
| [postmarketOS SM8250 kernel](https://gitlab.postmarketos.org/soc/qualcomm-sm8250/linux) | `sm8250-7.2.0_git20261010`, commit `3c5440e9dd3c3e3b5735ad8f1b22bdfd02c707d9`; `sources/reference/pmos-sm8250/` | Changes for related boards, including PM8150B charging work. This tag has no `alioth` DTS. |
| [Alioth postmarketOS work](https://github.com/nasaarmas/pmaports-alioth/tree/fef537b30e81c05cd226ca6b13ca3c888c361240) | `main`, commit `fef537b30e81c05cd226ca6b13ca3c888c361240`; `sources/reference/pmaports-alioth/` | Community board DTS patch against 6.19.6, boot notes and firmware manifests. |
| [ROCKNIX](https://github.com/ROCKNIX/distribution/tree/0864f4c89ac560d2c8a4d073fc80fe470d0b90ab/projects/ROCKNIX/devices/SM8250) | `next`, commit `0864f4c89ac560d2c8a4d073fc80fe470d0b90ab`; `sources/reference/rocknix/` | SM8250 patch series. In particular, `patches/linux/0011-qcom-pm8150b-charger.patch` contains charger and fuel gauge implementations used downstream. |
| [SteamOSforAlioth](https://github.com/xmkxabc/steamosforalioth/tree/febf41c9c6fccad3f348bd224c47aad93f324709) | `main`, commit `febf41c9c6fccad3f348bd224c47aad93f324709`; `sources/reference/steamosforalioth/` | Alioth board DTS, packaging and firmware notes. `external-and-mods/kernel-sm8250/soc.env` selects Linux 7.2.8 and ROCKNIX `20261001` for this reference. |
| [LineageOS alioth](https://github.com/LineageOS/android_device_xiaomi_alioth/tree/ed5194c1ff26d693a0cee3139d7a2495aefb282b) and [SM8250 common](https://github.com/LineageOS/android_device_xiaomi_sm8250-common/tree/ae56501ed9cedbd1a66047e0d3aea9f41a830aec) | Both `lineage-24.0`; `sources/reference/lineage-alioth/` and `sources/reference/lineage-sm8250-common/` | Android board configuration, blob inventories and packaging cross-check. Use the device-specific settings with the relevant branches of `BoardConfigCommon.mk`. |

## Interface references

- LineageOS `libinit/libvariant_xiaomi_alioth.cpp` distinguishes China `M2012K11AC`, Global `M2012K11AG` and India `M2012K11AI`. [Redmi K40 launch coverage](https://www.jiemian.com/article/5728017.html) · [POCO F3 specifications](https://www.mi.com/es/product/poco-f3/specs/)
- [AOSP boot header](https://source.android.com/docs/core/architecture/bootloader/boot-image-header) · [DTB/DTBO format](https://source.android.com/docs/core/architecture/dto/partitions) · [SM8250 video power-domain changes](https://lkml.indiana.edu/hypermail/linux/kernel/2608.2/04950.html)
- [V4L2 stateful decoding](https://docs.kernel.org/userspace-api/media/v4l/dev-decoder.html) · [Mesa Freedreno/Turnip](https://docs.mesa3d.org/drivers/freedreno.html) · [FFmpeg codecs](https://ffmpeg.org/ffmpeg-codecs.html) · [GStreamer V4L2](https://gstreamer.freedesktop.org/documentation/video4linux2/)
