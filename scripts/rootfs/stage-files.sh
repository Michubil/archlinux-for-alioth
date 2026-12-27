install_wlan_firmware() {
    local root=${SOURCE_ROOT:-$project}
    python3 "$project/scripts/rootfs/stage-inputs" "$root" "$BOOT_WLAN_MANIFEST" "$BOOT_WLAN_TARGET" \
        --wlan-source "$BOOT_WLAN_SOURCE" --stage-firmware "$1"
}

stage_update() {
    local bundle=$1/update modules=$2 release=$3
    install -d "$bundle/modules"
    ln "$1/boot.img" "$bundle/boot.img"
    python3 "$project/scripts/slots/stage-slot" copy-modules \
        "$modules/$release" "$bundle/modules/$release"
    install -m755 -t "$bundle" "$project/scripts/slots/stage-slot" \
        "$project/rootfs/overlay/usr/lib/alioth/alioth-"{mark-slot-successful,write-boot}
    install -m644 -t "$bundle" "$project/rootfs/overlay/usr/lib/systemd/system/alioth-trial."{timer,service}
    install -m644 -t "$bundle" "$project/rootfs/overlay/usr/lib/tmpfiles.d/90-alioth-thp.conf"
}

stage_rootfs_files() {
    local target=$1 root=${SOURCE_ROOT:-$project}
    local -a firmware_args=()
    case "$2" in
        image) firmware_args=(--stage-firmware "$target/usr/lib/firmware") ;;
        ci) ;;
        *) die "Unknown rootfs staging mode: $2" ;;
    esac
    bash -n "$root/$BOOT_USB_CONFIG"
    # shellcheck source=/dev/null
    source "$root/$BOOT_USB_CONFIG"
    [[ -n $USB_UDC && -n $USB_PRODUCT && -n $USB_NCM_HOST_MAC && -n $USB_NCM_DEV_MAC &&
       $USB_NCM_HOST_MAC != "$USB_NCM_DEV_MAC" ]] || die 'Invalid USB gadget settings'
    python3 "$project/scripts/rootfs/stage-inputs" "$root" "$BOOT_WLAN_MANIFEST" "$BOOT_WLAN_TARGET" \
        "$ROOTFS_ACCELERATOR_MANIFEST" --wlan-source "$BOOT_WLAN_SOURCE" \
        --usb "$USB_NCM_DEV_MAC" "$USB_NCM_ADDRESS" --stage-root "$target" "${firmware_args[@]}"
}
