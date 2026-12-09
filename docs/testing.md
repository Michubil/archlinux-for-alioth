# Alioth testing

## Continuous integration

The GitHub Actions workflow runs on pull requests, pushes to `main`, and manual runs. It uses an x86_64 runner with Arch build tools and fetches the Linux Stable tag selected in `devices/alioth/device.conf`. Each run starts with fresh build outputs. GitHub keeps the build logs and resolved Kconfig files as diagnostic artifacts. [Workflow](../.github/workflows/ci.yml)

| Check | Failure caught |
| --- | --- |
| ShellCheck and actionlint | Shell mistakes in the host tooling and initramfs scripts, and invalid workflow syntax or expressions |
| Linux Checkpatch | Coding-style and SPDX issues in the maintained patch series |
| Kbuild `W=1` and Sparse `C=1` | Extra compiler warnings and Sparse diagnostics in C files added or modified by the patch series |
| `build-kernel alioth bringup` and `build-kernel alioth production` | Patch application failures, unresolved or conflicting Kconfig requests, kernel link failures, and missing module dependency indices |
| Bring-up built-ins check | A RAM boot dependency missing from the effective `.config` or compiled as a module. The kernel build and packer enforce the same list. |
| Patched binding documents and Alioth DTB | Invalid binding documents, absent required schemas, board schema diagnostics, wrong root compatibles, and overlapping fixed memory reservations |
| DTB validator regression tests | The validator accepting diagnostics with a zero exit status or mishandling board identity or 64-bit reservations |

Both profiles run the normal build entry point. This follows Linux Kbuild's LLVM flow and pairs board DTB validation with a document check on the binding YAML files changed by the patch set. The built-in checks apply Alioth's requirements to the resolved config, in the same spirit as pmaports' `kconfigcheck`. [Linux LLVM build guide](https://docs.kernel.org/kbuild/llvm.html) · [Linux Devicetree schema guide](https://docs.kernel.org/devicetree/bindings/writing-schema.html) · [pmaports kconfigcheck](https://docs.nura.eco/pmaports/main/packaging/kernel-packages/kconfigcheck.html)

## Kernel code quality

Both CI builds pass `--check`. Checkpatch runs in the patched Linux Stable worktree so it can find compatible strings introduced by the series. The local policy keeps strict style checks and omits the upstream submission reminders for sign-offs, split binding patches and `MAINTAINERS` review. [Checkpatch documentation](https://docs.kernel.org/dev-tools/checkpatch.html) · [Local Checkpatch policy](../config/kernel/.checkpatch.conf)

Kbuild prepares the profile with `W=1` before enabling Sparse. It then rebuilds the objects for C files added or changed by the staged board patch set, with `W=1` for extra compiler warnings and `C=1` to check each recompiled source file with Sparse. The compiler warnings appear in the build log. Sparse diagnostics fail the check, and the build verifies that Sparse ran on each selected source. The subsequent full kernel build uses the profile's normal warning settings. [Kbuild documentation](https://docs.kernel.org/kbuild/kbuild.html) · [Sparse documentation](https://docs.kernel.org/dev-tools/sparse.html)

Use Smatch when the driver code grows enough to benefit from control-flow or cross-function analysis, starting with the affected driver objects. Use Coccinelle for a specific API migration or suspected error pattern. Select a relevant semantic patch with `COCCI`, run `MODE=report` against the affected driver directory with `M=`, and review the matches before editing. [Linux kernel testing guide](https://docs.kernel.org/dev-tools/testing-overview.html) · [Coccinelle documentation](https://docs.kernel.org/dev-tools/coccinelle.html)

## Local host checks

Use the toolchain and source setup from the build guide. The binding check uses the patched worktree created by the bring-up build. Install `actionlint` from Arch `extra` to check workflow changes locally. [Build guide](../README.md#build-an-alioth-kernel)

```bash
./scripts/check-shell
python3 -B -m unittest discover -s tests -v
sudo pacman -S --needed extra/sparse perl
uv pip install --python out/toolchain/dtschema/bin/python GitPython==3.2.1 ply==3.11
./scripts/build-kernel alioth bringup --check
./scripts/build-kernel alioth production --check
(
    set -o pipefail
    source devices/alioth/device.conf
    cd "out/alioth/$KERNEL_TAG/linux" || exit
    git diff --cached --name-only -z --diff-filter=ACMR -- 'Documentation/devicetree/bindings/*.yaml' |
        xargs -0r dt-doc-validate -u Documentation/devicetree/bindings
)
```

For changes to the RAM boot packer or initramfs, build a candidate locally with the documented stock WLAN files, signed regulatory database, and a test SSH public key. The packer checks input freshness, the AArch64 ELF headers, image size and page alignment, and round-trips the kernel and ramdisk through the image unpacker. Inspect `initramfs-files.txt` for the expected init, console, SSH and WLAN files. The hosted workflow ends at kernel and module artifacts. [Boot image guide](stage-3.3-first-boot.md)

The next packer regression tests should cover the raw ARM64 `Image` header, the DTB boundary after the gzip stream, and rejection of stale build artifacts. Use host-side fixtures for those cases and the stock inputs for the local candidate. [Alioth packaging comparison](review-pmaports-alioth.md#priorities)

## Device acceptance

Run these checks during an authorized Alioth hardware phase. Start with RAM boot and record the exact kernel release, boot console, and `dmesg` for each candidate. KernelCI uses a similar division between build jobs and lab tests. [First boot procedure](stage-3.3-first-boot.md) · [KernelCI Maestro](https://bot.kernelci.org/components/maestro/)

1. Verify boot to initramfs, USB ACM console, USB NCM and SSH. Check UFS and partition discovery in read-only mode.
2. Verify the selected WLAN board data, firmware load, Wi-Fi association, and reconnect. Check battery telemetry and thermal and watchdog behavior as the services that use them are brought up.
3. On the native Arch Linux ARM system, verify local boot, Btrfs, systemd and networking without NAS, then test NAS access and Podman independently.
4. Verify GPU rendering, VPU decode with the target formats, and DSP workloads independently. Record the actual bound driver and userspace acceleration path for each. [Accelerator validation](../devices/alioth/acceleration.md)

Use the pinned kernel's Devicetree and device error-log kselftests once userspace supports them. Save a known-good probe baseline before enabling presence comparisons. For the PM8150B driver, prioritize KUnit cases for signed current conversion, state-of-charge boundaries, and retry exhaustion with a mock regmap. Validate the real readings and interrupt behavior on Alioth. [Linux device testing](https://docs.kernel.org/dev-tools/testing-devices.html) · [Linux kernel testing guide](https://docs.kernel.org/dev-tools/testing-overview.html) · [PM8150B telemetry patch](../devices/alioth/patches/0002-power-supply-add-pm8150b-telemetry.patch)
