kernel_inputs_hash() (
    local commit
    shopt -s nullglob
    cd -- "$project" || exit
    commit=$(git -C sources/linux rev-parse --verify "refs/tags/$KERNEL_TAG^{commit}") || exit
    {
        printf 'tag=%s\ncommit=%s\nrev=%s\n' "$KERNEL_TAG" "$commit" "$KERNEL_REVISION"
        sha256sum -- scripts/build-kernel scripts/ci/check-modules scripts/dtc/check-dtb scripts/dtc/*.sh scripts/boot/wrap-arm64-image \
            scripts/kernel/*.sh scripts/kconfig/*.sh scripts/lib/*.sh \
            alioth.conf "$KERNEL_DTB_REQUIREMENTS" "${kernel_fragments[@]#"$project/"}" \
            kernel/patches/*.patch
    } | sha256sum | awk '{print $1}'
)

read_kernel_release() {
    local version=${KERNEL_TAG#v}
    if [[ $version != *.*.* ]]; then
        version+=.0
    fi
    kernel_release=$(< "$kbuild/include/config/kernel.release")
    [[ $kernel_release == "$version$kernel_localversion" ]] ||
        die "Expected kernel release $version$kernel_localversion, found $kernel_release"
}

check_kernel_build() {
    local file expected actual
    [[ -s $state ]] || die 'No completed kernel build. Run scripts/build-kernel.'
    for file in "$kbuild/arch/arm64/boot/Image" "$kbuild/arch/arm64/boot/dts/$KERNEL_DTB" \
        "$kbuild/include/config/kernel.release" "$kbuild/scripts/gen_init_cpio" \
        "$output/linux/scripts/gen_initramfs.sh"; do
        [[ -s $file && ! -L $file ]] || die "Missing kernel artifact: $file"
    done
    read_kernel_release
    [[ -s $output/modules/lib/modules/$kernel_release/modules.dep.bin ]] ||
        die "Missing installed modules for $kernel_release"
    expected=$(< "$state")
    actual=$(kernel_inputs_hash)
    [[ $actual == "$expected" ]] ||
        die 'Kernel inputs changed after the completed build. Run scripts/build-kernel.'
}

prepare_image_build() {
    load_config
    select_kernel_profile
    kbuild=$output/kbuild
    state=$output/kernel-build.state

    [[ -f $output/.build.lock ]] || die 'Run scripts/build-kernel first'
    exec 9<"$output/.build.lock"
    flock 9
    check_kernel_build
}

wrap_kernel_image() {
    python3 "$project/scripts/boot/wrap-arm64-image" "$1" "$BOOT_KERNEL_OFFSET" "$boot_window"
}
