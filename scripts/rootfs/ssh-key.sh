read_ssh_public_key() {
    local path=$1 key
    command -v ssh-keygen >/dev/null || die 'Required build tool missing: ssh-keygen'
    [[ -f $path ]] || die "Missing SSH public key file: $path"
    key=$(awk '
        NR != 1 || NF < 2 || $2 !~ /^[A-Za-z0-9+\/=]+$/ { exit 1 }
        $1 !~ /^(ssh-mldsa44-ed25519|ssh-ed25519|ssh-rsa|ecdsa-sha2-nistp(256|384|521))$/ { exit 1 }
        { print $1, $2 }
        END { if (NR != 1) exit 1 }
    ' < "$path") || die 'Supply exactly one OpenSSH public key without authorized_keys options'
    ssh-keygen -e -m RFC4716 -f /dev/stdin <<< "$key" >/dev/null || die 'Invalid OpenSSH public key'
    printf '%s\n' "$key"
}

install_ssh_public_key() {
    local root=$1 key=$2
    install -d -m0700 "$root/root/.ssh"
    printf '%s\n' "$key" > "$root/root/.ssh/authorized_keys"
    chmod 0600 "$root/root/.ssh/authorized_keys"
}
