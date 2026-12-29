die() {
    printf '%s\n' "$*" >&2
    exit 1
}

run() {
    printf '+'
    printf ' %q' "$@"
    printf '\n'
    "$@"
}

load_config() {
    local root=${SOURCE_ROOT:-$project}
    [[ -f $root/alioth.conf ]] || die "Missing alioth.conf in $root"
    config_root=$(realpath -e -- "$root")
    # shellcheck source=alioth.conf
    source "$config_root/alioth.conf"

    [[ $KERNEL_TAG =~ ^v([0-9]+\.[0-9]+)(\.[0-9]+)?$ ]] || die "Invalid KERNEL_TAG: $KERNEL_TAG"
    [[ $KERNEL_SERIES == "${BASH_REMATCH[1]}.y" ]] || die "$KERNEL_TAG is outside $KERNEL_SERIES"
    [[ $KERNEL_COMMIT =~ ^[0-9a-f]{40}$ ]] || die "Expected a full Linux Stable commit ID"
    [[ $KERNEL_REVISION =~ ^[1-9][0-9]*$ ]] || die "Invalid KERNEL_REVISION: $KERNEL_REVISION"
    [[ $KERNEL_DTB =~ ^[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+\.dtb$ ]] || die 'Invalid arm64 DTB target'
    [[ -n ${KERNEL_DTB_COMPATIBLE[0]:-} && -n ${KERNEL_DTB_REQUIRED_SCHEMAS[0]:-} ]] ||
        die 'Missing board compatible or required DTB schemas'
    [[ -s $config_root/$KERNEL_DTB_REQUIREMENTS ]] || die 'Missing DTB requirements'
    [[ -n ${BOOT_REQUIRED_BUILTINS[0]:-} ]] || die 'Missing boot requirements'
    [[ $BOOT_HEADER_VERSION == 0 ]] || die 'Unsupported boot header version'
    boot_window=$((BOOT_RAMDISK_OFFSET - BOOT_KERNEL_OFFSET))
    ((BOOT_PAGE_SIZE > 0 && boot_window > 0)) ||
        die 'Invalid boot image dimensions'
    ((BOOT_BASE % 0x200000 == 0 && BOOT_KERNEL_OFFSET == 0x80000)) ||
        die 'Alioth requires the legacy ABL entry at +512 KiB'
    [[ $ROOTFS_SECTOR_SIZE == 4096 ]] || die 'alioth.conf: use 4096-byte Btrfs sectors'
}
