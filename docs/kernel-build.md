# Alioth kernel build and configuration

## Host setup and build options

Run these commands from the project root on x86_64 Arch Linux with Python 3.14 or newer. Keep the full Linux Stable checkout at `sources/linux/`. Skip the clone if it already exists.

```bash
sudo pacman -S --needed base-devel git extra/clang extra/llvm extra/lld extra/bc kmod openssl python uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
./scripts/prepare-dtschema
```

The [kernel builder](../scripts/build-kernel) loads the DT schema environment and verifies the [pinned tag and commit](../alioth.conf). If the tag is missing from an existing checkout, fetch it with `source alioth.conf && git -C sources/linux fetch origin tag "$KERNEL_TAG"`.

Set `JOBS` to limit parallelism or `CCACHE=1` to reuse compiler outputs.

```bash
./scripts/build-kernel
```

## Boot image prerequisites

The boot image needs the [K11A WLAN firmware](server-hardware.md#firmware-input), the signed wireless regulatory database and the [initramfs userspace](../scripts/prepare-initramfs-userspace).

```bash
sudo pacman -S --needed android-tools cpio curl dtc gzip libarchive openssh util-linux wireless-regdb
./scripts/prepare-initramfs-userspace
```

Continue with the [installed system](system.md#host-build). Check the exit status of both the kernel build and the packer before deploying. A failed run can leave an old image at the same path.

## Upgrading Linux Stable

Use the official tag spelling. The first 7.4 release uses `v7.4` for Git and output directories, and `7.4.0-alioth` for the kernel release and module directory. A maintenance release uses a tag such as `v7.4.1`.

1. Confirm the Linux Stable remote with `git -C sources/linux remote get-url origin`. Fetch the candidate with `git -C sources/linux fetch origin tag v7.4`. Compare `git -C sources/linux rev-parse 'v7.4^{commit}'` with the peeled entry from `git -C sources/linux ls-remote origin 'refs/tags/v7.4^{}'`. Update the series, tag and commit together in [alioth.conf](../alioth.conf).
2. Compare the old and new trees for each [board patch](board.md#local-kernel-patches) and DTS override. Check equivalent behavior even when a patch still applies. For example, 7.4 supplies the KMS helper through a different Kconfig selection. Check the [target records](research/target-unit.md) before carrying a workaround from another device. Keep the [compiled DTB checks](../kernel/dtb-requirements.toml) when retiring backports.
3. Run [host checks](testing.md#local-host-checks) and build the kernel with CI warnings enabled. Use `sources/linux/scripts/diffconfig` to compare effective configurations when a previous build is available.

```bash
./scripts/check-project
KBUILD_EXTRA_WARN=e ./scripts/build-kernel
```

Rebuild the [boot image](#boot-image-prerequisites) with local firmware and use matching modules before [device acceptance](testing.md#device-acceptance).

For a kernel-only update, follow the [module and slot procedure](system.md#boot-slot-updates).

## Kernel configuration

The build applies [kernel/alioth.config](../kernel/alioth.config) on top of `allnoconfig`. It uses simplefb so the initramfs can [clear the boot logo](system.md#boot-display) with the virtual console disabled.

- Early WLAN initialization needs the [board firmware](server-hardware.md#firmware-input) in the initramfs. Reading the factory MAC from `persist` requires ext4 even with a Btrfs root.
- The server section includes algorithms [iwd probes at startup](https://kernel.googlesource.com/pub/scm/network/wireless/iwd/+/refs/heads/master/src/main.c).
- The build requires the Type-C HPD bridge and its KMS helper built in, plus an 8 MiB `no-map` ADSP heap. [Upstream support](research/sources.md#linux-74-on-alioth) · [Accelerator choices](acceleration.md)
- Hardened Usercopy checks default to off until enabled on the kernel command line.

## Build checks

The generated worktree at `out/<tag>/linux/` is temporary. Make lasting changes under [kernel/](../kernel/) or [alioth.conf](../alioth.conf). Arm64 dropped the endianness choice in 7.4. The [image wrapper](../scripts/wrap-arm64-image) checks the little-endian flag directly in the Image header.

For configuration failures, compare `kbuild/.config` with the [boot requirements](../alioth.conf). For device-tree failures, compare the compiled DTB with the [required properties](../kernel/dtb-requirements.toml). The [first boot record](research/target-unit.md#first-mainline-bring-up-slot-b-737-alioth-bringup) explains the kernel size limit and GPIO reservations.

## Build artifacts

The build writes to `out/<tag>/`.

| Path | Contents |
| --- | --- |
| `kbuild/arch/arm64/boot/` | `Image` and the board DTB under `dts/<KERNEL_DTB>` |
| `kbuild/` | Effective `.config`, `vmlinux`, `System.map` and the release in `include/config/kernel.release` |
| `modules/lib/modules/<kernelrelease>/` | Staged modules and `depmod` indices |
| `build.log`, `processed-schema.json` | Build output and processed DT schema database |

Builds and packers share a lock per tag. If a packer reports missing or stale `kernel-build.state`, rebuild the kernel before packaging. A failed rebuild can leave older artifacts on disk.
