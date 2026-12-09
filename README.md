# Arch Linux for Alioth

A native AArch64 Linux port for the Redmi K40 (`alioth`), using Arch Linux ARM.

The server design uses local UFS/Btrfs, Wi-Fi as its primary network, and optional NAS access after boot.

## Build an Alioth kernel

Install the Arch host packages and clone official Linux Stable once. For an existing checkout, fetch the tag selected in [device.conf](devices/alioth/device.conf) if it is missing.

```bash
sudo pacman -S --needed base-devel extra/clang extra/llvm extra/lld extra/bc kmod openssl shellcheck uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
uv venv out/toolchain/dtschema
uv pip install --python out/toolchain/dtschema/bin/python dtschema==2026.9
export PATH="$PWD/out/toolchain/dtschema/bin:$PATH"
./scripts/build-kernel alioth bringup
./scripts/build-kernel alioth production
```

The device tracks `linux-7.3.y` and pins `v7.3.7`. Update the device tag explicitly and prefer longterm series for planned migrations. Kbuild uses `ARCH=arm64 LLVM=1` and separate incremental profiles under `out/alioth/<tag>/`. Set `JOBS` to override the default 16 jobs. The build checks project shell scripts and validates the Alioth DTB before compiling and publishing the kernel. Local checkouts in `sources/` and build artifacts in `out/` are Git-ignored. [Kernel profiles](devices/alioth/kernel-config.md) · [Build record and artifact paths](docs/stage-3.2-kernel-build.md)

## Build a RAM boot candidate

Prepare the AArch64 tools with `scripts/prepare-bringup-userspace`, build the `bringup` profile, then run `scripts/build-boot-image alioth /path/to/client-key.pub`. The packer requires the completed-build record and rejects changes to its kernel inputs or outputs. The result is `out/alioth/<tag>/bringup/boot-image/boot.img`. [Build and first-boot guide](docs/stage-3.3-first-boot.md)

## Testing

Alioth CI builds both kernel profiles on x86_64 and checks the maintained kernel patches, changed C sources, shell scripts, patched Devicetree bindings, and board DTB. The testing guide covers local checks, RAM boot image verification, and the authorized device test sequence. [Testing guide](docs/testing.md)

## Device records

- [Board integration](devices/alioth/README.md) and [stock hardware evidence](devices/alioth/research/README.md)
- [Wi-Fi, power and thermal management](devices/alioth/server-hardware.md) and [accelerators](devices/alioth/acceleration.md)
- [Open audit findings](docs/review-grok-project.md), [verification through Phase 3.2](docs/review-phases-1-to-3.2.md) and [pmaports-alioth comparison](docs/review-pmaports-alioth.md)
