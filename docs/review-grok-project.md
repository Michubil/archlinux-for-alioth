# Alioth project audit

The laptop build and packaging records establish the current artifact layout. ABL handoff and device operation require hardware evidence. [Phase 3.2 build](stage-3.2-kernel-build.md) · [Phase 3.3 image](stage-3.3-first-boot.md) · [Phases 1–3.2 verification](review-phases-1-to-3.2.md)

## Build findings

| Finding | Impact and disposition |
| --- | --- |
| Kernel artifact publication | Resolved for the packer. A rebuild invalidates its completed-build record until the artifacts and modules are ready. The packer rejects a missing or mismatched record under the kernel lock. [Kernel build](../scripts/build-kernel) · [Packer gate](../scripts/build-boot-image) |
| Profile provenance | Each profile now records its pinned commit and local source, Kconfig and artifact state. A change to shared inputs makes the older profile's record stale even if its previous build log remains. [Build state](../scripts/lib/kernel-build-state) |
| Userspace publication | Resolved for concurrent runs. The packer holds a shared lock on the preparation cache while reading binaries, libraries and the package record. [Preparation](../scripts/prepare-bringup-userspace#L12) · [Packer](../scripts/build-boot-image) |
| Userspace trust and recovery | The Alpine bootstrap runs the verifier and takes its trust keys from the same cache. Cache entries become visible before validation. Use a separately trusted verifier and keyring and publish after verification. [Bootstrap](../scripts/prepare-bringup-userspace#L16) |
| Worktree recovery | Deleting an output worktree can leave its Git registration. An untrappable interruption during patch application can leave the index and source stamp out of sync. Both cases stop the next build before it can prepare the tree. [Source preparation](../scripts/build-kernel) |
| Toolchain provenance | The kernel build record includes the resolved commit. The build log records Clang and LLD versions. Exact executable and package provenance remains a separate improvement. [Phase 3.2 build](stage-3.2-kernel-build.md) |

## Production and hardware

- **ABL.** The installed ABL must accept legacy v0, handle the active DTBO, realign the appended FDT if necessary and pass usable RAM banks and reservations. The FDT file offset is recorded in the image build output. The 19,005,440-byte effective Image exceeds the 16,744,448-byte gap between the legacy kernel and ramdisk fields. Actual placement depends on ABL relocation. [Candidate format](stage-3.3-first-boot.md#boot-chain-and-image-format)
- **Diagnostics.** NCM and ACM share one composite gadget. The userspace ready marker prevents a fresh bind attempt after successful setup, while the kernel can bind a matching UDC again. Observe re-enumeration on the target. Use `dmesg` for live logs and verify Ramoops retention. Confirm the live command line and mounts. An inaccessible `rdinit` can take the kernel into normal root selection. The USB SSH client enforces hybrid ML-KEM on its own connections. Dropbear still advertises its supported algorithms. [USB setup](../initramfs/bringup/usb-debug#L27) · [Recovery procedure](stage-3.3-first-boot.md#recovery-decisions)
- **Server.** Install matching modules and firmware with the future Arch Linux ARM/Btrfs root. Preserve the K11A board-data selection and enable the separate MSM GPU path where the module loads. PMIC die zones lack cooling maps, and both profiles disable the timed thermal forced-poweroff fallback. Verify battery, charging, thermal and watchdog policy before unattended use. [WLAN and power](../devices/alioth/server-hardware.md) · [Accelerators](../devices/alioth/acceleration.md) · [Thermal policy source](../sources/linux/drivers/thermal/Kconfig#L52)

## Verified dispositions

- **DWC3 binding.** `USB_DWC3_QCOM=y` includes the legacy glue that matches the current `qcom,dwc3` wrapper and populates its `snps,dwc3` child. The bring-up `System.map` contains the driver's init symbol. Type-C negotiation, live UDC registration and host enumeration remain hardware checks. [Build rule](../sources/linux/drivers/usb/dwc3/Makefile#L55) · [Legacy driver](../sources/linux/drivers/usb/dwc3/dwc3-qcom-legacy.c#L916)
- **Btrfs checksums.** Production includes the libraries Btrfs calls for XXH64 and BLAKE2b. The disabled crypto API wrappers have no bearing on those implementations. [Btrfs checksum dispatch](../sources/linux/fs/btrfs/fs.c#L43)
- **Venus firmware selection.** The loader reads the DTS `firmware-name` before its default. The stock Alioth MDT is selected. PAS and runtime format support remain hardware checks. [Firmware selection](../sources/linux/drivers/media/platform/qcom/venus/firmware.c#L221)

## Grok sessions and reports

| Review scope | Session | Phase 3.3 | Full project | Follow-up |
| --- | --- | --- | --- | --- |
| Kernel, DTS and firmware | `01a2511c-1108-7943-8180-6fa5d115b19e` | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/stage-3.3/kernel.md) | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/all-project/kernel.md) | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/deep-dive/kernel.md) |
| Build and image | `01a2511c-1108-7943-8180-6fbd4de2f57a` | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/stage-3.3/build.md) | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/all-project/build.md) | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/deep-dive/build.md) |
| RAM init, USB and recovery | `01a2511c-1108-7943-8180-6fc0c5307be3` | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/stage-3.3/runtime.md) | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/all-project/runtime.md) | [Report](../out/grok-phase-2.1/workspace/review-stage-3.3/reports/deep-dive/runtime.md) |

Use the verified dispositions above for the DWC3 and Btrfs claims in the original outputs.
