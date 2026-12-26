publish_directory() {
    local stage=$1 destination=$2
    chmod 0755 "$stage"
    if [[ -e $destination ]]; then
        mv -T --exchange --no-copy -- "$stage" "$destination"
    else
        mv -T -- "$stage" "$destination"
    fi
}
