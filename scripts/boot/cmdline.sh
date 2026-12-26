require_boot_args() {
    local expected key arg
    local -a args matches
    read -r -a args <<< "$1"
    shift
    for expected in "$@"; do
        key=${expected%%=*}
        matches=()
        for arg in "${args[@]}"; do
            [[ $arg == "$key="* ]] && matches+=("$arg")
        done
        [[ ${#matches[@]} == 1 && ${matches[0]} == "$expected" ]] ||
            die "alioth.conf: expected exactly one '$expected'"
    done
}

boot_cmdline() {
    local slot=${1:-} release=${2:-} cmdline=$BOOT_CMDLINE
    if [[ -n $slot ]]; then
        [[ $slot =~ ^[ab]$ && $release =~ ^[a-zA-Z0-9._+-]+$ ]] ||
            die 'Invalid slot or kernel release'
    fi
    [[ $cmdline != *$'\n'* && $cmdline != *$'\r'* ]] ||
        die 'alioth.conf: put the command line on one line'
    [[ ! $cmdline =~ (^|[[:space:]])--([[:space:]]|$) ]] ||
        die 'alioth.conf: remove -- from the kernel command line'
    [[ $cmdline != *root=* && $cmdline != *androidboot.slot_suffix=* ]] ||
        die 'alioth.conf: leave root= and androidboot.slot_suffix= to ABL, use alioth.rootdev'
    [[ $BOOT_ROOT_PARTLABEL =~ ^[[:alnum:]_.-]+$ ]] || die 'alioth.conf: invalid BOOT_ROOT_PARTLABEL'
    require_boot_args "$cmdline" rdinit=/init console=ttynull \
        "alioth.rootdev=PARTLABEL=$BOOT_ROOT_PARTLABEL" alioth.rootsubvol=@
    [[ $cmdline != *alioth.release=* ]] || die 'The packer supplies alioth.release'
    if [[ -n $slot ]]; then
        cmdline=${cmdline/"alioth.rootsubvol=@"/"alioth.rootsubvol=@slot_$slot"}
        cmdline+=" alioth.release=$release"
    fi
    printf '%s\n' "$cmdline"
}
