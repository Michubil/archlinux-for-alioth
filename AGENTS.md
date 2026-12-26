# Redmi K40 (Alioth)

- Native Arch Linux ARM, x86_64 build host. Wi-Fi first, NAS-independent startup. Simplified Chinese root README.
- Use jj here and Git for Linux. Review status, diff and log. Separate commits, advance `main` after review, dry-run authorized pushes. Preserve published history.
- Preserve the full Linux Stable checkout. Check upstream support before porting. Use [kernel skills](skills/README.md). Maintenance releases get essential and security fixes until EOL.
- Run tests only on explicit request. Verify third-party tool provenance first.

## Handset

Obtain explicit user authorization for each phase, including direct and NAS-mediated reads. Overwriting `userdata` requires [storage migration checks](docs/system.md#storage-migration-and-recovery) and separate approval. [Manual slot confirmation](docs/system.md#manual-slot-confirmation) requires GPT write approval.

Separate build results from [device observations](docs/research/target-unit.md). Verify GPU, VPU and DSP independently.
