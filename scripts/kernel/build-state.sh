kernel_inputs_hash() (
    local commit
    shopt -s nullglob
    cd -- "$project" || exit
    commit=$(git -C sources/linux rev-parse --verify "refs/tags/$KERNEL_TAG^{commit}") || exit
    [[ $commit == "$KERNEL_COMMIT" ]] || die "$KERNEL_TAG no longer matches the pinned commit"
    {
        printf 'tag=%s\ncommit=%s\nrev=%s\n' "$KERNEL_TAG" "$commit" "$KERNEL_REVISION"
        sha256sum -- scripts/build-kernel scripts/ci/check-modules scripts/dtc/check-dtb scripts/dtc/*.sh scripts/boot/wrap-arm64-image \
            scripts/kernel/*.sh scripts/kernel/ld-thinlto scripts/kconfig/*.sh scripts/lib/*.sh \
            "${kernel_fragments[@]#"$project/"}" kernel/patches/*.patch || exit
        cd -- "$config_root" || exit
        sha256sum -- alioth.conf "$KERNEL_DTB_REQUIREMENTS"
    } | sha256sum | awk '{print $1}'
)

lock_kernel_output() {
    local before
    before=$(kernel_inputs_hash)
    flock 9
    inputs_hash=$(kernel_inputs_hash)
    [[ $inputs_hash == "$before" ]] || die 'Kernel inputs changed while waiting for the build lock'
}

read_kernel_release() {
    local version=${KERNEL_TAG#v}
    if [[ $version != *.*.* ]]; then
        version+=.0
    fi
    kernel_release=$(< "$kbuild/include/config/kernel.release")
    [[ $kernel_release == "$version$kernel_localversion" ]] ||
        die "Expected kernel release $version$kernel_localversion, found $kernel_release"
}

kernel_artifacts() (
    local file modules=modules/lib/modules/$kernel_release
    local -a files=(
        kbuild/arch/arm64/boot/Image "kbuild/arch/arm64/boot/dts/$KERNEL_DTB"
        kbuild/.config kbuild/include/config/kernel.release
        kbuild/scripts/gen_init_cpio linux/scripts/gen_initramfs.sh
    )
    cd -- "$output" || exit
    for file in "${files[@]}"; do
        [[ -f $file && -s $file && ! -L $file ]] || die "Missing kernel artifact: $file"
    done
    [[ -x kbuild/scripts/gen_init_cpio && -x linux/scripts/gen_initramfs.sh ]] ||
        die 'Initramfs tools must be executable'
    sha256sum --zero -- "${files[@]}" || exit

    cd -- "${1:-$output}" || exit
    files=()
    [[ -s $modules/modules.dep && -s $modules/modules.dep.bin ]] ||
        die "Missing installed modules for $kernel_release"

    shopt -s globstar nullglob dotglob
    for file in modules modules/**; do
        [[ ! -L $file ]] || die "Unexpected module symlink: $file"
        [[ -d $file ]] && continue
        [[ -f $file ]] || die "Unexpected module entry: $file"
        files+=("$file")
    done
    sha256sum --zero -- "${files[@]}"
)

kernel_artifacts_hash() (
    kernel_artifacts "$@" | sha256sum | awk '{print $1}'
)

check_kernel_build() {
    local inputs artifacts actual
    [[ -s $state ]] || die 'No completed kernel build. Run scripts/build-kernel.'
    read -r inputs artifacts < "$state"
    [[ $inputs_hash == "$inputs" ]] ||
        die 'Kernel inputs changed after the completed build. Run scripts/build-kernel.'
    read_kernel_release
    actual=$(kernel_artifacts_hash)
    [[ $actual == "$artifacts" ]] ||
        die 'Kernel artifacts changed after the completed build. Run scripts/build-kernel.'
}

prepare_image_build() {
    local inputs_hash
    load_config
    select_kernel_profile
    kbuild=$output/kbuild
    state=$output/kernel-build.state

    [[ -f $output/.build.lock ]] || die 'Run scripts/build-kernel first'
    exec 9<"$output/.build.lock"
    lock_kernel_output
    check_kernel_build
}

wrap_kernel_image() {
    python3 "$project/scripts/boot/wrap-arm64-image" "$1" "$BOOT_KERNEL_OFFSET" "$boot_window" "${@:2}"
}
