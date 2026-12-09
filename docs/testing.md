# Alioth testing

## Continuous integration

The GitHub Actions workflow runs on pull requests, pushes to `main` (ignoring `**.md` documentation-only changes), and manual runs. It builds `bringup` and `production` in parallel inside an x86_64 Arch container against the Linux Stable tag pinned in `devices/alioth/device.conf`, uploading `build.log` and resolved `.config` on failure. [Workflow](../.github/workflows/ci.yml)

| Check | Failure caught |
| --- | --- |
| `build-kernel alioth bringup` and `build-kernel alioth production` | Patch application failures, unresolved or conflicting Kconfig requests, kernel link failures, and missing module dependency indices |
| Bring-up built-ins check | A required bring-up dependency missing from the effective `.config` or compiled as a module. The kernel build and packer enforce the same list. |
| Alioth DTB validation (`scripts/check-kernel-dtb`) | Missing required schemas, board schema diagnostics, wrong root compatibles, and overlapping fixed memory reservations |

## Local host checks

Use the toolchain and source setup from the build guide. [Build guide](../README.md#构建内核)

```bash
./scripts/build-kernel alioth bringup
./scripts/build-kernel alioth production
```

For changes to the bring-up packer or initramfs, build a candidate locally with the documented stock WLAN files, signed regulatory database, and an Ed25519 SSH public key. The packer checks input freshness, AArch64 ELF headers, image size and page alignment, and round-trips the kernel and ramdisk through `unpack_bootimg`. [Boot image guide](stage-3.3-first-boot.md)

## Device acceptance

Run these checks during an authorized Alioth hardware phase on inactive slot B while keeping slot A intact. [First boot procedure](stage-3.3-first-boot.md)

1. Verify boot to initramfs, USB ACM console, USB NCM/SSH, and read-only UFS/partition discovery. *(Verified on `7.3.7-alioth-bringup`.)*
2. Verify WLAN firmware load (`wlan0`), persistent MAC provisioning, 5 GHz association, reconnect, PM8150B telemetry, thermal readings, and watchdog reset.
3. On native Arch Linux ARM, verify local boot, Btrfs, systemd, and networking without NAS, then test optional NAS access and Podman independently.
4. Verify GPU rendering, VPU decode/encode with target formats, and ADSP/CDSP workloads independently. [Accelerator validation](../devices/alioth/acceleration.md)
