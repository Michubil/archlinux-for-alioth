# Alioth kernel build and configuration

## Host setup and build options

Run these commands from the project root on x86_64 Arch Linux with Python 3.14. Keep the full Linux Stable checkout at `sources/linux/`. Skip the clone if it already exists.

```bash
sudo pacman -S --needed base-devel git extra/clang extra/llvm extra/lld extra/bc kmod openssl python uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
./scripts/prepare-dtschema
```

The [kernel builder](../scripts/build-kernel) loads the DT schema environment and verifies the [pinned tag and commit](../devices/alioth/device.conf). If the tag is missing from an existing checkout, fetch it with `source devices/alioth/device.conf && git -C sources/linux fetch origin tag "$KERNEL_TAG"`.

Choose a [profile](#kernel-profiles). Set `JOBS` to limit parallelism or `CCACHE=1` to reuse compiler outputs.

```bash
./scripts/build-kernel alioth bringup
./scripts/build-kernel alioth production
```

## Boot image prerequisites

Both image profiles need the [K11A WLAN firmware](../devices/alioth/server-hardware.md#firmware-input), the signed wireless regulatory database and a shared [initramfs userspace](../scripts/prepare-initramfs-userspace).

```bash
sudo pacman -S --needed android-tools cpio curl dtc gzip libarchive openssh util-linux wireless-regdb
./scripts/prepare-initramfs-userspace
```

Continue with the [RAM image](bringup.md#host-build-and-artifacts) or [installed system](production.md#host-build). Check the exit status of both the kernel build and the packer before deploying. A failed run can leave an old image at the same path.

## Upgrading Linux Stable

Use the official tag spelling. The first 7.4 release uses `v7.4` for Git and output directories, and `7.4.0` for the kernel release and module directory prefix. A maintenance release uses a tag such as `v7.4.1`.

1. Confirm the Linux Stable remote with `git -C sources/linux remote get-url origin`. Fetch the candidate with `git -C sources/linux fetch origin tag v7.4`. Compare `git -C sources/linux rev-parse 'v7.4^{commit}'` with the peeled entry from `git -C sources/linux ls-remote origin 'refs/tags/v7.4^{}'`. Update the series, tag and commit together in [device.conf](../devices/alioth/device.conf).
2. Compare the old and new trees for each [board patch](../devices/alioth/README.md#local-kernel-patches) and DTS override. Check equivalent behavior even when a patch still applies. For example, 7.4 supplies the KMS helper through a different Kconfig selection. Check the [target records](../devices/alioth/research/target-unit.md) before carrying a workaround from another device. Keep the [compiled DTB checks](../devices/alioth/config/dtb-requirements.toml) when retiring backports.
3. Run [host checks](testing.md#local-host-checks) and build both profiles with CI warnings enabled. Compare the effective configurations with the kernel's `scripts/diffconfig` when a previous build is available.

```bash
./scripts/check-project alioth
KBUILD_EXTRA_WARN=e ./scripts/build-kernel alioth bringup
KBUILD_EXTRA_WARN=e ./scripts/build-kernel alioth production
for profile in bringup production; do
    sources/linux/scripts/diffconfig out/alioth/{v7.3.8,v7.4}/"$profile"/kbuild/.config
done
```

Both builds generate a small archive from [devices.list](../initramfs/devices.list) using the same Kbuild tools as the boot packers. Rebuild the [boot images](#boot-image-prerequisites) with local firmware and use matching production modules before [device acceptance](testing.md#device-acceptance).

For a kernel-only update, follow the [production module and slot procedure](production.md#boot-slot-updates).

## Kernel profiles

[Shared Kconfig](../config/kernel/) and [Alioth hardware](../devices/alioth/config/hardware.config) apply to both profiles. [Bring-up](../devices/alioth/config/bringup.config) adds panel and USB serial diagnostics for a RAM session. To load a module there, copy its dependencies from the matching build.

[Production](../devices/alioth/config/production.config) uses simplefb so the initramfs can [clear the boot logo](production.md#boot-display) with the virtual console disabled.

- Early WLAN initialization needs the [board firmware](../devices/alioth/server-hardware.md#firmware-input) in the initramfs. Reading the factory MAC from `persist` requires ext4 even with a Btrfs root.
- The [server fragment](../config/kernel/server.config) includes algorithms [iwd probes at startup](https://kernel.googlesource.com/pub/scm/network/wireless/iwd/+/refs/heads/master/src/main.c).
- Both profiles require the Type-C HPD bridge and its KMS helper built in, plus an 8 MiB `no-map` ADSP heap. [Upstream support](../devices/alioth/research/sources.md#linux-74-on-alioth) · [Accelerator choices](../devices/alioth/acceleration.md)
- Hardened Usercopy checks default to off until enabled on the kernel command line. [Security settings](../config/kernel/security.config)

## Build checks

The shared tree at `out/alioth/<tag>/linux/` is generated. Make lasting changes in the [fragments](../config/kernel/) or [board inputs](../devices/alioth/). Arm64 dropped the endianness choice in 7.4. The [image wrapper](../scripts/wrap-arm64-image) checks the little-endian flag directly in the Image header.

For configuration failures, compare `kbuild/.config` with the [profile requirements](../devices/alioth/boot.conf). For device-tree failures, compare the compiled DTB with the [required properties](../devices/alioth/config/dtb-requirements.toml). The [first boot record](../devices/alioth/research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) explains the kernel size limit and GPIO reservations.

## Build artifacts

Each profile writes to `out/alioth/<tag>/<profile>/`.

| Path | Contents |
| --- | --- |
| `kbuild/arch/arm64/boot/` | `Image` and the board DTB under `dts/<KERNEL_DTB>` |
| `kbuild/` | Effective `.config`, `vmlinux`, `System.map` and the release in `include/config/kernel.release` |
| `modules/lib/modules/<kernelrelease>/` | Staged modules and `depmod` indices |
| `build.log`, `processed-schema.json` | Build output and processed DT schema database |

Both profiles share a build lock per tag. A queued build exits before replacing artifacts if its inputs change while waiting. Restart it after finishing edits. If a packer reports missing or stale `kernel-build.state`, rebuild that profile before packaging. A failed rebuild can leave older artifacts on disk.
