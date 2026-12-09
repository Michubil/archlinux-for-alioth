# Alioth hardware acceleration

## Hardware and Linux interfaces

| Block | Interface and reserved firmware memory |
| --- | --- |
| Adreno 650 | MSM DRM render node, GEM/PRIME and GMU power management. ZAP uses 8 KiB at `0x8681a000`. |
| Venus | SM8250 HFI v6, V4L2 memory-to-memory and PAS ID 9. Firmware uses 5 MiB at `0x86e00000`. |
| ADSP | PAS ID 1, SMEM GLINK/RPMsg and FastRPC. Firmware uses 37 MiB at `0x8bb00000`, with a separate 8 MiB reusable heap. |
| CDSP | PAS ID 18, SMEM GLINK/RPMsg and FastRPC. Firmware uses 20 MiB at `0x87800000`. |

Load the headless GPU with `options msm separate_gpu_kms=1` in modprobe configuration or the [kernel argument](config/acceleration.cmdline). MSM otherwise binds the GPU as a display component. Keep stock speed bins and upstream OPPs. ADSP and CDSP boot automatically when their PAS driver probes and must announce FastRPC over GLINK. CDSP supports unsigned process domains. ADSP requires the appropriate signed domain. [Hardware mapping](research/hardware.md#p1-accelerators-and-media-interfaces)

## Firmware staging

The K11A manifest selects stock SQE, GMU and intact ZAP ELF, plus the signed Venus, ADSP and CDSP MDT images and their load segments. The renamed `a650_zap.mbn` remains the original ELF. Keep each MDT with its listed segments and install the resulting files under `/lib/firmware` where the modules first probe. PAS acceptance depends on the installed firmware. [Manifest](firmware/k11a-acceleration.files) · [Provenance](research/vendor.md#firmware-provenance)

```sh
stock="$PWD/sources/reference/firmware/stock"
firmware="$PWD/out/alioth/firmware"
(
    set -e
    while read -r source_file firmware_file; do
        install -Dm0644 "$stock/$source_file" "$firmware/$firmware_file"
    done < devices/alioth/firmware/k11a-acceleration.files
)
```

## 4K HEVC, HDR and DMA-BUF

Choose Venus on this tag. Its decoder exposes P010 and can expose Qualcomm-compressed QC10C. Iris on SM8250 rejects the Gen1 bit-depth event, and enabling it suppresses the Venus SM8250 match. The Venus and Iris encoder input tables expose NV12. P010 encode requires a corresponding exposed input format.

The candidate pipeline is HEVC Main 10 → Venus P010 → Adreno HDR-to-SDR → NV12 → Venus H.264/HEVC. Export decoded buffers through `VIDIOC_EXPBUF` and import the GPU output through `V4L2_MEMORY_DMABUF` where both devices accept the format and allocation. Match modifiers, planes, strides, alignment and synchronization. Preserve source color and HDR metadata through tone mapping and signal the converted SDR output. Use a copy or conversion when layouts disagree. [V4L2 DMA-BUF](https://docs.kernel.org/userspace-api/media/v4l/dmabuf.html) · [DRM buffer exchange](https://docs.kernel.org/userspace-api/dma-buf-alloc-exchange.html) · [Vulkan format modifiers](https://docs.vulkan.org/refpages/latest/refpages/source/VK_EXT_image_drm_format_modifier.html)

## First hardware checks

- Check the effective carveouts, signed firmware, Adreno render node, speed bin, runtime PM and SMMU faults.
- Check Venus formats, controls, 4K Main 10 decode, NV12 encode and concurrent throughput. Validate each DMA-BUF direction and the resulting HDR-to-SDR values.
- Verify ADSP and CDSP remoteproc/GLINK separately, including FastRPC device creation, one native call on each required process domain, IOMMU assignment and restart behavior.
