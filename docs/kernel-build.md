# Alioth kernel build and configuration

## Host setup and build options

Run these commands from the project root on x86_64 Arch Linux with Bash 5.3+ and Python 3.14+. Keep the full Linux Stable checkout at `sources/linux/`. Skip the clone if it already exists.

```bash
sudo pacman -S --needed base-devel git extra/clang extra/llvm extra/lld extra/bc kmod openssl python uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
./scripts/dtc/prepare-schema
```

The [kernel builder](../scripts/build-kernel) loads the DT schema environment and verifies the [pinned tag and commit](../alioth.conf). If the tag is missing from an existing checkout, fetch it with `source alioth.conf && git -C sources/linux fetch origin tag "$KERNEL_TAG"`.

The builder uses `nproc` workers by default. Set `JOBS` to limit checkout and compilation parallelism. To reuse compiler outputs across clean builds, install `ccache` and set `CCACHE=1`.

Set `THINLTO_CACHE=1` to reuse ThinLTO results across links. LLD stores the cache under `thinlto/` in the profile output directory with a 1 GiB pruning target. Each linker invocation uses the selected job count. To enable both caches, run `CCACHE=1 THINLTO_CACHE=1 ./scripts/build-kernel`.

With either cache enabled, the build timestamp defaults to `SOURCE_DATE_EPOCH` or the pinned Linux commit time. An explicit `KBUILD_BUILD_TIMESTAMP` takes precedence.

```bash
./scripts/build-kernel
```

For incremental builds, keep `out/<tag>/` and rerun the same command. The builder applies patches in a temporary Git index and updates only changed source files. Kbuild schedules the board DTB, schema database, kernel and modules together. DTB validation runs after compilation and must pass before modules are installed.

## Boot image prerequisites

The boot image needs the [K11A WLAN firmware](server-hardware.md#firmware-input), the signed wireless regulatory database and the [initramfs userspace](../scripts/boot/prepare-userspace).

```bash
sudo pacman -S --needed android-tools extra/apk-tools extra/alpine-keyring cpio dtc gzip libarchive util-linux wireless-regdb
./scripts/boot/prepare-userspace
```

Continue with the [installed system](system.md#host-build). Check the exit status of both the kernel build and the packer before deploying. A failed run can leave an old image at the same path.

## Upgrading Linux Stable

Use the official tag spelling. The first 7.4 release uses `v7.4` for Git and output directories, and `7.4.0-<rev>-alioth` (set via `KERNEL_REVISION` in [alioth.conf](../alioth.conf), e.g. `7.4.0-2-alioth`) for the kernel release and module directory. A maintenance release uses a tag such as `v7.4.1`.

For the same stable tag, increment `KERNEL_REVISION` when changing a kernel configuration fragment or patch. CI compares the final tree with the pull request or push base and rejects revision reuse for those changes or a revision decrease. A new stable tag can start at revision 1. Both image builders check the full release against the tag, revision and selected profile.

1. Confirm the Linux Stable remote with `git -C sources/linux remote get-url origin`. Fetch the candidate with `git -C sources/linux fetch origin tag v7.4`. Compare `git -C sources/linux rev-parse 'v7.4^{commit}'` with the peeled entry from `git -C sources/linux ls-remote origin 'refs/tags/v7.4^{}'`. Update the series, tag and commit together in [alioth.conf](../alioth.conf).
2. Compare the old and new trees for each [board patch](board.md#local-kernel-patches), including the Alioth DTS carried by [0009](../kernel/patches/0009-arm64-dts-qcom-add-xiaomi-redmi-k40-alioth.patch). Check equivalent behavior even when a patch still applies. For example, 7.4 supplies the KMS helper through a different Kconfig selection. Check the [target records](research/target-unit.md) before carrying a workaround from another device. Keep the [compiled DTB checks](../kernel/dtb-requirements.toml) when retiring backports.
3. Run [host checks](testing.md#local-host-checks) and build the kernel with CI warnings enabled. Use `sources/linux/scripts/diffconfig` to compare effective configurations when a previous build is available.

```bash
./scripts/check-project
KBUILD_EXTRA_WARN=e ./scripts/build-kernel
```

Rebuild the [boot image](#boot-image-prerequisites) with local firmware and use matching modules before [device acceptance](testing.md#device-acceptance).

For a kernel-only update, follow the [module and slot procedure](system.md#boot-slot-updates).

## Profiling kernel

The default `production` build uses only `kernel/arch/arm64/configs/alioth.config`. To add [performance instrumentation](../kernel/arch/arm64/configs/profiling.config), select the same profile for the kernel and each image built from it:

```bash
KERNEL_PROFILE=profiling ./scripts/build-kernel
KERNEL_PROFILE=profiling ./scripts/build-boot-image
```

For a rootfs build, pass `KERNEL_PROFILE=profiling` after `sudo` and before `./scripts/build-rootfs`. Slot image builds use the same profile variable with the usual `--slot` argument. The profiling build uses `out/<tag>/profiling/` and a distinct release (e.g. `7.4.0-2-profiling-alioth`). Keep its `kbuild/vmlinux` and modules for symbolization. Omit the variable to return to production.

The builder checks the effective configuration for Arm PMUv3, perf events, CPU frequency statistics, scheduler statistics, tracepoints and dynamic function and graph tracing. This does not install userspace `perf`, start a recording or relax access controls. PMU availability and supported events still depend on the handset. After an authorized boot, check `/sys/bus/event_source/devices/`, `/sys/devices/system/cpu/cpufreq/policy*/stats/time_in_state`, `/proc/schedstat` and `available_tracers` under the tracefs mount. Check `kernel.sched_schedstats` before interpreting scheduler counters. Use the same profile and tracing state on both sides of a performance comparison.

## Kernel configuration

The build applies [kernel/arch/arm64/configs/alioth.config](../kernel/arch/arm64/configs/alioth.config) on top of `allnoconfig`. It uses simplefb so the initramfs can [clear the boot logo](system.md#boot-display) with the virtual console disabled.

- Early WLAN initialization needs the [board firmware](server-hardware.md#firmware-input) in the initramfs. Reading the factory MAC from `persist` requires ext4 even with a Btrfs root.
- The server section includes algorithms [iwd probes at startup](https://kernel.googlesource.com/pub/scm/network/wireless/iwd/+/refs/heads/master/src/main.c).
- The build requires the Type-C HPD bridge and its KMS helper built in, plus an 8 MiB `no-map` ADSP heap. [Upstream support](research/sources.md#linux-74-on-alioth) · [Accelerator choices](acceleration.md)
- Hardened Usercopy checks default to off until enabled on the kernel command line.

## Build checks

The generated worktree at `out/<tag>/linux/` is temporary. Make lasting changes under [kernel/](../kernel/) or [alioth.conf](../alioth.conf). Arm64 dropped the endianness choice in 7.4. The [image wrapper](../scripts/boot/wrap-arm64-image) checks the little-endian flag directly in the Image header.

For configuration failures, compare `kbuild/.config` with the [boot requirements](../alioth.conf). For device-tree failures, compare the compiled DTB with the [required properties](../kernel/dtb-requirements.toml). The [boot record](research/target-unit.md#boot-and-recovery) explains the ramdisk offset and GPIO reservations.

## Build artifacts

The build writes to `out/<tag>/`.

| Path | Contents |
| --- | --- |
| `kbuild/arch/arm64/boot/` | `Image` and the board DTB under `dts/<KERNEL_DTB>` |
| `kbuild/` | Effective `.config`, `vmlinux`, `System.map` and the release in `include/config/kernel.release` |
| `modules/lib/modules/<kernelrelease>/` | Staged modules and `depmod` indices |
| `build.log`, `processed-schema.json` | Build output and processed DT schema database |

Builds and packers share a lock per tag and profile. Packaging verifies the recorded inputs, Image, DTB, effective configuration, release, initramfs tools and installed module tree against `kernel-build.state`. Rebuild after upgrading from the old state format or if a packer reports missing or changed artifacts. A failed rebuild can leave older artifacts on disk.
