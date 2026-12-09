# Phase 3.2 Alioth kernel build

Linux Stable `v7.3.7` at `c75c928bb4af01748aa107d9fb254e7ac79c49a9`. The Arch x86_64 host used a Ryzen 7 8845H and 16 jobs. Signed Arch `extra` packages supplied Clang/LLVM/LLD `23.1.5-1` and `bc` `1.08.2-1`. Host tools included Make 4.4.1, Bison 3.8.2, Flex 2.7.9, OpenSSL 4.1.1 and kmod 34.4.

## Host and commands

```bash
tool_dir="$PWD/out/toolchain/arch-23.1.5/usr"
export PATH="$tool_dir/bin:$PWD/out/toolchain/dtschema/bin:$PATH" LD_LIBRARY_PATH="$tool_dir/lib"
scripts/build-kernel alioth bringup
scripts/build-kernel alioth production
```

The script sets `ARCH=arm64 LLVM=1 LLVM_IAS=1` and `LOCALVERSION=-alioth-$profile`. It uses a patched worktree in `out/alioth/v7.3.7/linux` and separate `O=` directories. With `source`, `output`, `fragments` and `module_stage` set by the script, the logged Kbuild operations are:

```bash
export KCONFIG_CONFIG="$output/.config"
env KCONFIG_WARN_UNKNOWN_SYMBOLS=1 KCONFIG_WERROR=1 \
    scripts/kconfig/merge_config.sh -n -s -O "$output" "${fragments[@]}"
make -C "$source" O="$output" ARCH=arm64 LLVM=1 -j16 qcom/sm8250-xiaomi-alioth.dtb
make -C "$source" O="$output" ARCH=arm64 LLVM=1 -j16 Image modules
make -C "$source" O="$output" ARCH=arm64 LLVM=1 -j16 \
    INSTALL_MOD_PATH="$module_stage" modules_install
```

The build entry points run ShellCheck on project shell code. Before compiling the kernel and modules, `build-kernel` builds only the selected DTB and runs `dt-mk-schema` directly. The DTB gate requires the schemas named by the device configuration and rejects validation diagnostics even when `dt-validate` exits zero. It also checks the compatible strings and fixed `/reserved-memory` intervals. Each profile saves its validated database as `processed-schema.json` beside the Kbuild directory. [Host setup](../README.md#build-an-alioth-kernel)

## Link fix

Built-in Qualcomm Type-C selects `DRM_AUX_HPD_BRIDGE`. Its missing `DRM_KMS_HELPER` dependency caused unresolved `drm_atomic_helper_bridge_*` symbols. The device patch makes the bridge select its helper. Type-C stays built in, MSM stays modular, and DPU, MDP4 and MDP5 stay disabled. [Patch](../devices/alioth/patches/0003-drm-bridge-select-kms-helper-for-aux-hpd.patch)

## Build artifacts

Paths are relative to `out/alioth/v7.3.7/<profile>/`. Releases are `7.3.7-alioth-bringup` and `7.3.7-alioth-production`. Each profile has one Alioth DTB and 44 AArch64 modules with dependency and alias indices. Kbuild runs `depmod` against `System.map`. The staged module directory maps to `/usr/lib/modules/<kernelrelease>/` on Arch Linux ARM.

The build entry point removes the profile's `kernel-build.state` before rebuilding and publishes a new record after Kbuild, module installation, input verification and a final managed source check succeed. The record tracks the pinned commit and hashes the source inputs and kernel files used by the RAM image packer, excluding logs and debug artifacts. The staged module tree still has its own file-state check. A failed rebuild leaves the profile ineligible for packing. Rebuild if the record is missing or does not match. The initial state-record rebuild took 30 s for bring-up and 21 s for production.

| Profile | Completed build | Incremental | Logs in profile directory |
| --- | ---: | ---: | --- |
| Bring-up | 17 s after link fix | 7 s | `terminal.log`, `rebuild.log`, `build.log` |
| Production | 175 s from a fresh output tree | 6 s | `full-build.log`, `build.log` |

| Artifact | Path | Bring-up bytes | Production bytes |
| --- | --- | ---: | ---: |
| Image | `kbuild/arch/arm64/boot/Image` | 18,450,440 | 16,680,968 |
| vmlinux | `kbuild/vmlinux` | 23,906,792 | 21,939,792 |
| Alioth DTB | `kbuild/arch/arm64/boot/dts/qcom/sm8250-xiaomi-alioth.dtb` | 120,404 | 120,404 |
| System.map | `kbuild/System.map` | 3,339,680 | 3,201,579 |
| Config | `kbuild/.config` | 136,289 | 135,287 |
| Module tree, apparent size | `modules/lib/modules/<kernelrelease>/` | 4,923,667 | 4,561,964 |

Firmware loads from the filesystem. Early WLAN needs the K11A bundle and signed regulatory database in the initramfs. Accelerator modules use their firmware when loaded. [WLAN](../devices/alioth/server-hardware.md#firmware-input-for-the-first-k40-image) · [Accelerators](../devices/alioth/acceleration.md#firmware-staging)
