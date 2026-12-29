# Alioth testing

## Continuous integration

Use the [Alioth quality gate](../.github/workflows/ci.yml) for branch protection. For kernel failures, download `alioth-diagnostics` for the available logs and resolved `.config`.

The kernel job reports the restored cache key, compiler hit rates and build time in the job summary. It prefers a cache for the pinned commit, then falls back to the same Linux stable series, Clang version and warning mode. The production cache key excludes the profiling fragment. The source cache still requires an exact tag and commit match.

Before pushing, run `./scripts/ci/check-revision --jj-base main@origin` to compare the working copy with the last fetched upstream branch. CI uses the same rule with the pull request or push base. For the same stable tag, the revision may never decrease and must increase for changes under `kernel/arch/arm64/configs/` or `kernel/patches/`. Manual dispatch and initial pushes without a base skip the comparison.

Local and CI builds check the staged modules before replacing the installed tree. To repeat the check after publication, pass the build directory to `./scripts/ci/check-modules` (for example, `./scripts/ci/check-modules out/v7.4`). The builder checks permissions, compares modules, load order, built-in metadata and the dependency index with Kbuild, and repeats the A/B installer's `modinfo` lookup. The byte comparison assumes the standard unstripped, unsigned and uncompressed build.

## Local host checks

Run the [static checks and regression tests](../scripts/check-project) from the repository root on Arch Linux with Bash 5.3+ and Python 3.14+.

```bash
sudo pacman -S --needed actionlint lychee python ruff shellcheck systemd
./scripts/check-project
```

Host regressions use sample firmware in a temporary root. The A/B regression packs a sample boot image and modules with the production bundler. It runs the bundled installer and checks the candidate root before the simulated boot write. Btrfs snapshots, module metadata queries and device access are simulated.

[Kernel validation](kernel-build.md#build-checks) uses the compiled outputs. Full images require [local firmware and packaging tools](kernel-build.md#boot-image-prerequisites). Driver initialization and workload results require device evidence.

## Device acceptance

Obtain explicit authorization for each phase. For an installed system, see [boot slot updates](system.md#boot-slot-updates) or [A/B system updates](slot-updates.md). Record the running release, slot and hardware observations in the [target-unit log](research/target-unit.md).

### After authorized migration

1. Verify `switch_root` to local Btrfs and systemd as PID 1. Check the mounted subvolumes, root writability, `systemd-growfs-root.service` and the resulting filesystem size.
2. Log in with the provisioned SSH key and verify a local write.
3. Compare `androidboot.slot_suffix` with the intended slot and both GPT copies. Review the read-only dry run, obtain GPT write authorization and [confirm the slot manually](system.md#manual-slot-confirmation) before the next restart.
4. After an authorized restart, verify the persistent write and the confirmed slot's success flag in both GPT copies.

### System stability

Check temperatures and battery current under load, clean shutdown and watchdog reset. During authorized recovery exercises, record the actual fallback slot and whether it can access the root filesystem.

### Functional hardware

Use matching kernel modules, [device firmware](acceleration.md#firmware-staging) and native workload tools.

| Scope | Acceptance evidence |
| --- | --- |
| Wi-Fi | Verify association, reconnect, DNS, time sync and SSH access. |
| GPU | Verify render readback from a native Mesa workload across idle and wake cycles. |
| VPU | Verify HEVC Main 10 decode, NV12 encoder input, output dimensions and end-of-stream handling. |
| DSP | Verify native FastRPC calls on ADSP and CDSP separately. |

Record GPU, VPU and DSP results separately in the [target-unit log](research/target-unit.md). Check Docker with network storage unavailable. Exercise optional remote mounts separately.
