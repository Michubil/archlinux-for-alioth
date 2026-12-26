use_dtschema() {
    local version
    version=$(/usr/bin/python3 -c 'import sysconfig; print(sysconfig.get_python_version())')
    dtschema_venv=$project/out/toolchain/dtschema-$version
    export PATH="$dtschema_venv/bin:$PATH"
}
