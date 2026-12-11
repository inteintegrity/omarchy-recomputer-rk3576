#!/usr/bin/env bash
set -euo pipefail
work=/var/tmp/recomputer-omarchy-20261209
grep -qx recomputer-rk3576-vendor-offline-20261209 "$work/task-id"
pid=5098
if [[ -r "/proc/$pid/cmdline" ]]; then
    command_line=$(tr '\0' ' ' <"/proc/$pid/cmdline")
    [[ "$command_line" == *'/usr/bin/pacman pacman -Syu --noconfirm --needed sudo openssh python mkinitcpio kmod uboot-tools mesa mesa-utils libdrm hyprland foot uwsm'* ]]
    [[ "/proc/$pid/root" -ef "$work/rootfs" ]]
    # The recorded operation is still retrieving packages, before installation.
    tail -1 /mnt/d/rk3576/Omarchy/artifacts/2026-12-09-omarchy-prototype/logs/rootfs-install.txt | grep -qx ':: Retrieving packages...'
    kill -INT "$pid"
    echo 'Stopped only the verified ARM pacman download operation.'
fi
