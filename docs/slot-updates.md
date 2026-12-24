# Alioth A/B system updates

**Hardware validation pending.** The [running 7.4 installation](../devices/alioth/research/target-unit.md#linux-740-production-boot) uses B with root `@`. The first trial leaves both intact. Schedule the first switch with physical access to bootloader Fastboot. Obtain authorization for each handset phase, including reads, partition writes, activation, restart and GPT confirmation.

| Running system | Inactive target | Candidate root after publication |
| --- | --- | --- |
| B with `@` or `@slot_b` | `boot_a` | `@slot_a` |
| A with `@slot_a` | `boot_b` | `@slot_b` |

Each slot gets its own kernel, initramfs, modules, system packages, pacman database and network configuration. New root images share `@home`, `@srv`, `@var-log` and `@snapshots`. Existing installations keep their current mounts. Review `findmnt -R /` and `btrfs subvolume list -o /` first. A Btrfs snapshot excludes nested subvolumes. A plain `/srv` inside the root will diverge between slots. Migrate persistent service data separately before relying on rollback. Quiesce writers during snapshots and check application data compatibility across versions. Never share the entire `/var/lib` or assume a root rollback reverses database migrations.

## Prepare the candidate

Build on the host. Examples assume B is confirmed and A is inactive. Reverse the letters on the next update.

```bash
./scripts/build-kernel alioth production
./scripts/build-production-boot-image alioth --slot a
```

Transfer the entire trusted `out/alioth/<tag>/production/boot-image-a/update/` directory over SSH into a root-controlled directory on the phone. Preserve executable modes. It contains the boot image, matching modules and indices, the [staging tool](../scripts/stage-alioth-slot) and the trial helpers. Keep the bundle together even across builds with identical release strings.

On the handset, run as root from the bundle. Use an empty mountpoint. Check free space for the update and retained roots.

```bash
install -d -m700 /run/alioth-top
mount -t btrfs -o subvolid=5 /dev/disk/by-partlabel/userdata /run/alioth-top
btrfs filesystem usage /run/alioth-top
./stage-alioth-slot plan --slot a --top /run/alioth-top
```

**First conversion of A** will stop at the stock `dtbo_a`. Review both slots, firmware compatibility and AVB state first. Erasing `dtbo_a` and replacing `boot_a` retire the original Android boot path. Only with separate authorization and a verified successful B fallback, use bootloader Fastboot to erase the inactive DTBO on the identified device. Return to B and repeat the checks. The tool requires all 32 MiB of the target DTBO to read as zero. It never modifies DTBO, vbmeta, ABL or the partition layout.

```bash
./stage-alioth-slot prepare --slot a --top /run/alioth-top
```

This creates `/run/alioth-top/@slot_a.new` and changes only its root mount in fstab. The candidate carries a pending trial marker. For a kernel-only upgrade, proceed directly to publication. For a system update, run the desired package transaction inside the candidate, for example with `arch-chroot /run/alioth-top/@slot_a.new pacman -Syu` if arch-install-scripts is available. Review package hooks, SSH access, firewall and network settings. Exit the chroot and unmount its auxiliary mounts before continuing.

## Publish and switch

After authorizing the inactive boot write, run on the handset.

```bash
./stage-alioth-slot publish --slot a --top /run/alioth-top
umount /run/alioth-top
```

Publication replaces the candidate's module directory for this release, enables the confirmation timer, syncs the filesystem, writes and verifies the inactive boot image, then publishes the root. If `@slot_a` already exists, inspect it before passing `--replace-inactive`. The exchange leaves the displaced inactive root at `@slot_a.new`. Review and remove that subvolume separately before preparing another A update. No automatic pruning occurs.

**Stop on any failure.** The boot partition write and Btrfs rename are separate operations. An interruption can leave the inactive slot incomplete. Stay on the confirmed source and repair the candidate before activating it.

Enter bootloader Fastboot over USB. For remote maintenance with a USB host already available, `systemctl reboot --reboot-argument=bootloader` requests this mode on the handset. Verify entry before relying on it remotely. The [USB host helper](../scripts/activate-alioth-slot) requires GNU timeout and Android Fastboot. Select the known serial from `fastboot devices`.

```bash
./scripts/activate-alioth-slot "$SERIAL" a --activate
```

The helper checks product, unlock state, snapshot status and the confirmed source slot. It delegates selection to Fastboot. After selection it verifies that the previous slot is still successful and the target is bootable, unconfirmed and has retries left. If a post-switch check fails, inspect the slot state in Fastboot before rebooting. No Linux-side partition GUID changes or qbootctl assumptions are required.

## Confirm remotely or recover

Reconnect over the intended SSH route within **10 minutes of boot**. Check the mounted root, release, services and application access. Follow [manual confirmation](production.md#manual-slot-confirmation) with the trial slot as the expected suffix. Only the explicitly authorized `--mark-successful` operation writes GPT. It verifies both copies after writing and removes the pending marker. A working gateway or a listening SSH port alone never confirms the trial.

The [timer](../devices/alioth/overlay/etc/systemd/system/alioth-trial.timer) applies only while `/etc/alioth-trial` exists. At timeout the slot tool takes the same lock as confirmation, checks both GPTs, the running slot, root, release and fallback status, records the remaining count and requests a reboot. ABL controls retry consumption and fallback. Each unconfirmed attempt gets a fresh window. If the counter stops decreasing or the fallback is invalid, the service refuses another timed reboot. Check `journalctl -b -u alioth-trial.service`. Early hangs before systemd and failures of the shared filesystem may still require physical intervention.

For manual recovery from a failed A trial, verify that B is the previous bootable system, then select it with `fastboot -s "$SERIAL" --set-active=b` and, on success, `fastboot -s "$SERIAL" reboot`. Check success flags again after login. Fastboot selection can clear them.

Before unattended use, verify both directions with a known working image. With recovery access and explicit authorization, leave one trial unconfirmed, record retry counts across resets and verify that the previous kernel, root and remote SSH actually return. Separately verify early boot failures and watchdog resets. [Device acceptance](testing.md#device-acceptance)
