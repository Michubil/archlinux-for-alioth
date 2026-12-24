# Alioth hardware acceleration

## Hardware and Linux interfaces

| Block | Interface and reserved firmware memory |
| --- | --- |
| Adreno 650 | MSM DRM render node, GEM/PRIME and GMU power management. ZAP uses 8 KiB at `0x8681a000`. |
| Venus | SM8250 HFI v6, V4L2 memory-to-memory and PAS ID 9. Firmware uses 5 MiB at `0x86e00000`. |
| ADSP | PAS ID 1, SMEM GLINK/RPMsg and FastRPC. Firmware uses 37 MiB at `0x8bb00000`. FastRPC assigns a separate 8 MiB `no-map` heap to the DSP at probe. |
| CDSP | PAS ID 18, SMEM GLINK/RPMsg and FastRPC. Firmware uses 20 MiB at `0x87800000`. |

Production loads MSM as a module. The [modprobe configuration](overlay/etc/modprobe.d/alioth-msm.conf) sets `separate_gpu_kms=1` for headless rendering. The GPU uses stock speed bins and upstream OPPs. ADSP and CDSP boot automatically when their PAS driver probes and must announce FastRPC over GLINK. CDSP supports unsigned process domains. ADSP requires the appropriate signed domain. [Hardware mapping](research/hardware.md#p1-accelerators-and-media-interfaces)

## Firmware staging

The [K11A manifest](firmware/k11a-acceleration.files) maps paths under `sources/reference/` to `/usr/lib/firmware/`. SQE and GMU come from the [upstream checkout](research/sources.md). The [image installer](../../scripts/check-image-inputs) reads the installed SQE header because the stock revision failed the first GPU query. The signed ZAP, Venus, ADSP and CDSP images come from the [stock extracts](research/vendor.md#firmware-provenance).

## 4K HEVC, HDR and DMA-BUF

The [hardware fragment](config/hardware.config) selects Venus. Iris on SM8250 rejects the Gen1 bit-depth event, and enabling it suppresses the Venus SM8250 match. Identify the encoder and decoder by `/sys/class/video4linux/video*/name`. Their device numbers changed across boots. Set HEVC on the decoder OUTPUT queue and request input buffers before enumerating CAPTURE formats. On Alioth, P010 appeared after session initialization. QC10C depends on a 10-bit source change. The encoder accepted NV12 and returned NV12 for a P010 request. Set the encoder input crop explicitly for visible heights below the aligned allocation. [Live interface checks](research/target-unit.md#production-interface-checks)

The candidate pipeline is HEVC Main 10 → Venus P010 → Adreno HDR-to-SDR → NV12 → Venus H.264/HEVC. Export decoded buffers through `VIDIOC_EXPBUF` and import the GPU output through `V4L2_MEMORY_DMABUF` where both devices accept the format and allocation. Match modifiers, planes, strides, alignment and synchronization. Preserve source color and HDR metadata through tone mapping and signal the converted SDR output. Use a copy or conversion when layouts disagree. [V4L2 DMA-BUF](https://docs.kernel.org/userspace-api/media/v4l/dmabuf.html) · [DRM buffer exchange](https://docs.kernel.org/userspace-api/dma-buf-alloc-exchange.html) · [Vulkan format modifiers](https://docs.vulkan.org/refpages/latest/refpages/source/VK_EXT_image_drm_format_modifier.html)

## First hardware checks

The [Linux 7.3.8 runs](research/target-unit.md#p1-workloads-on-linux-738) verified OpenGL ES render readback, short 4K Main 10 decode and NV12 encode runs, grayscale DMA-BUF exchange and separate FastRPC capability queries.

Linux 7.4 uses upstream MSM interrupt handling, power rails and fence waits. The [earlier GPU query failure](research/target-unit.md#production-interface-checks) came from outdated SQE firmware. After confirming the firmware revision, repeat render, idle, wake and process exit cycles. Record any GMU timeouts or blocked exits separately from Venus drain errors.

Linux 7.4 still attaches the ADSP heap before setting the 32-bit DMA mask in `fastrpc_rpmsg_probe()`. This can trigger a DMA range warning at probe. The [DTB checks](config/dtb-requirements.toml) verify the ADSP reference and constrain the heap to the 2–4 GiB window. Check the actual end address against `0xffffffff` and query both DSPs separately. [Earlier allocation and probe results](research/target-unit.md#production-interface-checks)

[Outstanding workload checks](research/target-unit.md#remaining-follow-ups) · [P1 acceptance](../../docs/testing.md#functional-hardware)
