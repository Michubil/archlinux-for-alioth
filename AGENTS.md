# ARM64 Linux device porting

## Scope

- Develop only for Redmi K40 (`alioth`) on the x86_64 laptop. Phone connections, NAS-mediated phone work, flashing, reboots and partition changes require an explicitly authorized hardware phase.
- Run native AArch64 Linux with official Arch Linux ARM userspace. Exclude Android kernels, Android containers, compatibility layers, chroot and proot from the target runtime. Native Linux service containers may use Docker.
- Use Wi-Fi as the primary network and keep startup and core services independent of NAS. Validate GPU, VPU and DSP separately. Establish media formats and acceleration paths from evidence.

## Kernel and build

- Use official Linux Stable as the sole formal kernel source. Preserve its complete tree in a separate checkout. Use vendor and community trees, firmware and mailing-list patches as research references.
- Record the kernel series, release tag and independent lifecycle state per device. `active` receives features, fixes and LTS migrations. `maintenance` stays on its final LTS with security and essential fixes. `eol` receives no maintenance.
- Check upstream drivers, SoC support, bindings and firmware first. Keep shared dependencies and unrelated upstream code. Use hardware evidence, standard bindings and minimal device patches. Drop patches when upstream supersedes them.
- Use AArch64 Kconfig and upstream Kbuild with Arch Clang/LLVM. Keep outputs outside the source checkout. Start hardware bring-up from RAM.
- Consult the relevant [kernel skill](skills/README.md) for patch messages, regression attribution, stable backports and related-instance searches.

## Project boundaries

- Keep device Kconfig, patches, DTS and firmware inputs with the device. Let generic tools consume simple device configuration.
- Separate Arch Linux ARM and server integration from hardware adaptation. Keep service configuration, data, network identity and domains portable. Use standard media interfaces.
- Add directories and tooling when required by current Alioth work. Prefer Linux, systemd and Kbuild interfaces.

## Workspace conventions

- Write project documentation and comments in English. Reply in Simplified Chinese when the user writes in Chinese or requests it.
- Use dedicated editing tools. Search with `rg` first and keep output concise. Prefer `pacman` for official packages and `paru` for AUR packages.
- Run backups, tests, smoke tests and hash computations only when explicitly required. Establish provenance before using third-party executables or scripts.
