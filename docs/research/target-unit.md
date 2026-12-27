# Redmi K40 handset observations

These observations cover one China Redmi K40 (`M2012K11AC`, `alioth`, [firmware `OS1.0.3.0.TKHCNXM`](hardware.md)) from 2026-12-09 to 2026-12-27.
For operating procedures see [system installation and recovery](../system.md) and [A/B updates](../slot-updates.md).

## Latest recorded boot

On 2026-12-27, slot B booted `7.4.0-2-alioth` #3 (Build ID `0c7eeba3d4aaf6d0cb1f426495dce44dcf566b30`) after an authorized in-place update with matching modules and readback verification on `boot_b`.
`systemd` reached `running` with zero failed units, zero error-level journal entries and 42 loaded modules; `/proc/iomem` confirmed kernel code at `0xa0200000` without alignment warnings, and GPU (`renderD128`), VPU (`video0`, `video1`) and DSP (`fastrpc-adsp`, `fastrpc-cdsp`) nodes registered.

- **Verified kernel optimizations** — `dmesg` reported `CPU features: detected: Common not Private translations`; `cpuidle` defaulted to `teo`, `workqueue.power_efficient` to `Y`, `net.core.default_qdisc` to `fq` with `bbr`, and THP to `enabled=[madvise]`, `defrag=[defer]`, `shmem_enabled=[never]` (`1,281` hugepage fault allocations and `29` collapses with `0` fallbacks and `0` compaction stalls).
- **CPU tuning** — Comparing `7.4.0-alioth` (`generic`) against `-mtune=cortex-a77` showed no clear net gain, so CPU-specific tuning was dropped.

Earlier on 2026-12-24, slot B booted `7.4.0-alioth-production` #4 after an authorized in-place update from `7.3.8-alioth-production` #6.
Readback of the 10,645,504-byte `boot_b` image matched staging, as did all 55 modules and their indices.
The previous module tree remained installed. This boot did not exercise the [A/B trial and rollback path](../slot-updates.md).

| Area | Linux 7.4.0 observations |
| --- | --- |
| Boot | B retained `successful=1 retry=7`. Btrfs mounted `/dev/sda35[/@]` read-write. systemd reported `running` with zero failed units and no error-level journal entries in the first three minutes. |
| Network | Wi-Fi SSH returned at MTU 1480. PCIe negotiated 5 GT/s despite missing `vdda` and `vddpe-3v3` supplies. |
| USB | Type-C bound in sink/device mode with a dummy `vdd-vbus` supply. NCM had its static address but no carrier. No host was attached. |
| Storage | UFS skipped a clock scaling request while scaling was suspended. No I/O errors appeared. |
| Battery | Voltage, temperature and state of charge were readable. `charge_full` and `cycle_count` returned no data. |
| Accelerators | Adreno exposed `renderD128` and Venus registered both video nodes. ADSP and CDSP ran with FastRPC nodes. The ADSP DMA warning recurred. Workloads and power transitions remain unverified on 7.4. |

PM8150B logged `fuel gauge history unavailable: -34`. The 19-byte history cell starts at SDAM offset `0x80`.
[Patch 0005](../../kernel/patches/0005-nvmem-qcom-spmi-sdam-match-nvmem-size-to-raw-register-offsets.patch) corrects the provider's address window. Its effect on this handset remains unverified.

## Linux 7.4 idle and service measurements

On December 27, `7.4.0-2-alioth` ran one 60-second idle trial each with `menu` and `teo`, in that order. All 13 samples of `policy7` with `teo` read 844.8 MHz. With `menu`, the median was also 844.8 MHz and the maximum was 1632 MHz. Five-second sampling can miss short frequency changes. These readings cannot establish power savings.

The December 26 baseline used `7.4.0-alioth` (generic). The December 27 run used `7.4.0-2-alioth`. Both runs used loopback and excluded the first five requests per service. DNS queried the local cache over UDP. Each HTTP request opened a fresh connection to a container's published port, fetched `/` and read up to 4096 response bytes.

| Service | Samples per run | Dec 26 median (ms) | Dec 26 P95 (ms) | Dec 27 median (ms) | Dec 27 P95 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cached DNS | 115 | 0.980 | 1.515 | 0.683 | 0.924 |
| Gitea | 30 | 9.941 | 46.769 | 9.621 | 12.719 |
| Miniflux | 30 | 18.608 | 56.605 | 18.054 | 38.227 |
| OpenList | 30 | 9.324 | 18.215 | 2.762 | 6.880 |
| Vaultwarden | 30 | 9.795 | 23.048 | 2.974 | 6.212 |

Several kernel settings changed together. These two runs cannot isolate the effect of any one setting or predict Wi-Fi latency.

## Device and storage

The Snapdragon 870 identified as SM8250 v2.1 (SoC ID 356, revision `0x20001`).
The unit has 8 GB LPDDR5 and a 128 GB WDC SDINFDK4-128G UFS device (revision 1270, six LUNs).
UEFI Fastboot reported `alioth`, `unlocked=yes`, `secure=yes`, `anti=1`, two slots and 4 KiB logical blocks.

| Partition label | Observed device | Size | Use |
| --- | --- | ---: | --- |
| `boot_a` / `boot_b` | `sde12` / `sde37` | 192 MiB each | Kernel and initramfs |
| `dtbo_a` / `dtbo_b` | `sde18` / `sde43` | 32 MiB each | Slot-specific overlays |
| `persist` | `sda22` | 64 MiB | ext4, factory WLAN address |
| `super` | `sda30` | 8.5 GiB | Android dynamic partitions |
| `userdata` | `sda35` | 106.30 GiB | Shared Btrfs storage |

On 2026-12-12, migration replaced the Android F2FS filesystem on `userdata`. Switching boot slots cannot restore its contents.
Fastboot rejected a single 523,928,032-byte sparse transfer despite advertising 768 MiB. Four segments with `-S 128M` succeeded.
Resetting the USB connection restored Fastboot queries. On first boot, systemd grew the 4 GiB image to 106.30 GiB.

## Boot and recovery

- **Fastboot** — With stock `dtbo_a` active, `fastboot boot` returned `OKAY` but USB never disconnected and the bootloader kept answering queries. Linux 7.3.7 booted from `boot_b` with `dtbo_b` erased.
- **Ramdisk** — A 16 MiB offset overlapped the roughly 18.5 MiB uncompressed kernel. Moving the ramdisk to 32 MiB resolved the splash-screen hang.
- **GPIO** — Adding `gpio-reserved-ranges = <28 4>, <40 4>` to TLMM resolved a hang during `sm8250-pinctrl` probe.
- **Kernel placement** — On 7.3.8 #3, `/proc/iomem` showed kernel code at `0xa0080000` despite a +2 MiB header offset. On 7.3.8 #4, a +512 KiB wrapper with a 1.5 MiB branch placed kernel code at `0xa0200000` without an alignment warning.
- **Memory** — All 22 fixed reservations in the live stock FDT matched the mainline DTB. The 1 MiB Ramoops region at `0xb0000000` fit in the gap before `0xb0400000`.
- **Recovery** — On 7.3.8 a cold restart left pstore empty. A warm restart preserved both console and kernel logs. Rebooting to `bootloader` reached Fastboot. Selecting A cleared its success flag.

## Slot confirmation

The first installed boot on B showed `retry=6 successful=0`. Both `/proc/cmdline` and `/chosen/bootargs` lacked `androidboot.slot_suffix`, so the dry run refused confirmation.
The [Qualcomm ABL implementation](https://gitlab.com/Codeaurora/abl_tianocore_edk2/blob/797918c3bf59e2d65b4acb2acdfd6883a0605ee1/QcomModulePkg/Library/BootLib/UpdateCmdLine.c) skips the suffix when it finds `root=` anywhere in the command line, including `alioth.root=`.
Renaming that argument to `alioth.rootdev=PARTLABEL=userdata` restored `androidboot.slot_suffix=_b`.

The dry run then validated both GPT copies. [Manual confirmation](../system.md#manual-slot-confirmation) updated the backup before the primary.
Readback matched on both copies. B changed to `0x007f000000000000` (`active=1 retry=7 successful=1 unbootable=0`), and A retained `0x0072000000000000`.
B stayed confirmed after restart.

## Linux 7.3.8 measurements

The following results cover the installed system in December 2026. Network rates are from the handset's perspective.

### Wi-Fi

QCA6390 negotiated PCIe Gen2 ×1. Only the root port (`17cb:010b`) and WLAN endpoint (`17cb:1101`) shared IOMMU group 6.
The initial `wlan0` MAC was all zeros. Provisioning used `/wlan_mac.bin` on `persist` (`wlan0=` followed by 12 hex digits).

A direct `iw` scan worked while iwd listed no station. [DefaultInterface=ath11k_pci](../../rootfs/overlay/etc/iwd/main.conf) preserved the interface and factory MAC.
The station joined a 5 GHz WPA2 network with two streams at 80 MHz. Autoconnect survived a radio cycle and reboot. DHCP, DNS, NTP and direct SSH worked.

The December 13–14 measurements predate WLAN RPS support on the handset.

| Workload | Change | Result |
| --- | --- | --- |
| Ten HTTP ranges, 80 MiB total, default IRQs | DMA to DMA-FQ | 3.95 to 13.20–17.29 MiB/s. The link rate also varied. |
| Ten LAN TCP streams, DMA-FQ | Split data IRQs across CPUs 4–6 | RX rose from 291.0 to 394.4 Mbit/s and TX from 281.2 to 543.4 Mbit/s. |

Each LAN case ran once for eight seconds near the router. During receive, CPU0 softirq time fell from 99.5% to 6.1%, while CPU5 reached 98.3%.

### USB NCM

SSH worked over the direct USB link from the NAS (`192.168.77.1/30`) to the handset (`192.168.77.2/30`), including with Wi-Fi down.
DWC3 was alone in its IOMMU group. On the 480 Mbit/s link, DMA-FQ raised one-way RX/TX from 126.51/126.39 to 308.64/335.28 Mbit/s with the IRQ on CPU0.
After restart, DWC3 ran on CPU4 and UFS interrupts stayed on CPU0. Both payloads matched in a 40-second duplex run. The NAS recorded 24 additional TX drops.

### UFS

Only `1d84000.ufshc` occupied its IOMMU group. With 1 MiB blocks, a single direct reader improved from 31.11 MiB/s under strict DMA to 179.20–182.65 MiB/s after reboot with DMA-FQ.
The WriteBooster buffer reported its full allocation. Additional DDR bandwidth requests gave no sustained benefit.

At a 37.5 MHz minimum, short reads could stay in G1. The [300 MHz minimum](../../rootfs/overlay/usr/lib/udev/rules.d/80-alioth-ufs.rules) kept the link at HS-G4.
Three CPU7 passes with 128 KiB blocks measured 66.38–128.14 MiB/s at the lower minimum and 127.13–128.42 MiB/s at 300 MHz.
A later reboot still produced an 83.82 MiB/s first pass at G4. Reading 4 GiB in 1 MiB blocks changed little (160.29 to 163.21 MiB/s).

Idle clock gating, Hibern8 and runtime suspend still worked. SCSI and Btrfs error counters did not increase.
Active power cost and sustained write throughput remain unmeasured.

### CPU and thermal measurements

CPU7 ran at a median 3.1872 GHz alone for 20 seconds and 2.8416 GHz with all eight CPUs busy for 30 seconds.
The all-core run peaked at 81.0 °C on the CPU and 37.8 °C on the board. With USB input limited to 500 mA, median battery current was −1.241 A.

On December 26 at 17:26:30 UTC+8, with PD disabled in the board source, three samples three seconds apart showed a 1.5 A SMB5 input limit and TCPM reporting 5 V and 0 A. The battery was full at 4.397 V and 23 °C; net current was −0.488, −2.441 and −0.976 mA. No load was applied for this observation. Neither actual USB input power nor sustained all-core power balance was measured.

The CPU board, quiet board, USB connector, charger and Wi-Fi thermistors returned live readings.
Wi-Fi used PM8150L channel `0x52` with GPIO5 in high impedance. The unpopulated XO input returned −40 °C.

### Restart and timekeeping

On December 20, the RTC restore service used the previous boot's sample before timesyncd started.
After synchronization, `since_epoch` agreed with `date +%s` while the PM8150 raw counter retained its own time base.
Wi-Fi SSH and Docker services returned. The installed system also reported an active watchdog with a 30-second timeout.
Watchdog reset, extended offline operation and battery loss remain unverified.

### Adreno rendering

The first DRM query returned `ENXIO` with stock SQE `0x093` below the `0x095` minimum.
With upstream SQE `0x112` and GMU v2.1.8, the query reported GPU ID 650 and a 670 MHz maximum.
Mesa 26.3.1 exposed OpenGL ES 3.2. All 1,048,576 pixels matched across 16 offscreen 256×256 frames. Runtime PM suspended the GPU after close.

### Venus and DMA-BUF

- **Decode** — P010 appeared after allocating HEVC OUTPUT buffers. Six 3840×2160 Main 10 frames decoded to 3840×2176 with a 7,680-byte stride. All 12 sampled luma values matched.
- **Encode** — Explicit NV12 input crops yielded 1920×1080 H.264 and 3840×2160 HEVC. Without crops the heights were 1088 and 2176.
- **Buffer exchange** — Adreno converted P010 luma to 8-bit NV12 with neutral chroma for DMA-BUF import by the H.264 encoder. The maximum sampled error was two levels. This sequential run left color conversion, HDR and sustained throughput untested.

Two failures remain open. A 720p H.264 drain after `V4L2_ENC_CMD_STOP` timed out with an SMMU fault on SID `0x2100` and a firmware exception.
HFI recovered. Later runs used `STREAMOFF` and bypassed the failing drain.
Both 4K HEVC encodes requested 366 MHz, rounded to 507 MHz above the 444 MHz OPP limit, and logged `-ERANGE`.

### FastRPC

ADSP and CDSP each announced FastRPC over GLINK. Separate `FASTRPC_IOCTL_GET_DSP_INFO` calls returned distinct capabilities.
The 8 MiB ADSP heap occupied `0xff800000–0xffffffff`. Probe warned about the DMA range before setting the 32-bit mask.
Signed ADSP and unsigned CDSP application workloads and restart behavior remain unverified.
