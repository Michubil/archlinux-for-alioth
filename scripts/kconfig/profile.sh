check_boot_builtins() {
    local line symbol
    local -a config
    local -A builtins=()
    mapfile -t config < "$1"
    for line in "${config[@]}"; do
        case $line in
            CONFIG_COMPAT=[ym]|CONFIG_ANDROID_BINDER_IPC=[ym])
                die 'Alioth requires native AArch64 userspace. Disable CONFIG_COMPAT and CONFIG_ANDROID_BINDER_IPC' ;;
            CONFIG_*=y) builtins[${line%=y}]=1 ;;
        esac
    done

    for symbol in ARM64 ARM64_4K_PAGES BLK_DEV_INITRD RD_GZIP \
        DEVTMPFS PROC_FS SYSFS TMPFS UNIX98_PTYS INET \
        USB_GADGET USB_CONFIGFS USB_CONFIGFS_NCM CONFIGFS_FS FW_LOADER \
        "${BOOT_REQUIRED_BUILTINS[@]}"; do
        [[ ${builtins[CONFIG_$symbol]-} ]] || die "Kernel requires CONFIG_$symbol=y"
    done
}

select_kernel_profile() {
    output=$project/out/$KERNEL_TAG
    kernel_localversion=-alioth
    kernel_fragments=("$project/kernel/arch/arm64/configs/alioth.config")
    case ${KERNEL_PROFILE-production} in
        production) ;;
        profiling)
            output+=/profiling
            kernel_localversion=-profiling-alioth
            kernel_fragments+=("$project/kernel/arch/arm64/configs/profiling.config")
            BOOT_REQUIRED_BUILTINS+=(PERF_EVENTS ARM_PMU HW_PERF_EVENTS ARM_PMUV3
                CPU_FREQ_STAT SCHEDSTATS FTRACE EVENT_TRACING FUNCTION_TRACER
                DYNAMIC_FTRACE FUNCTION_GRAPH_TRACER)
            ;;
        *) die 'KERNEL_PROFILE must be production or profiling' ;;
    esac

    kernel_cpu_tune=${KERNEL_CPU_TUNE-generic}
    case $kernel_cpu_tune in
        generic) ;;
        cortex-a55|cortex-a77)
            output+=/$kernel_cpu_tune
            kernel_localversion="-$kernel_cpu_tune$kernel_localversion"
            ;;
        *) die 'KERNEL_CPU_TUNE must be generic, cortex-a55 or cortex-a77' ;;
    esac
}
