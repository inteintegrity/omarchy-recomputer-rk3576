#!/usr/bin/env bash
set -u
pid=5098
if [[ -r /proc/$pid/cmdline ]]; then
    echo COMMAND
    tr '\0' ' ' </proc/$pid/cmdline; echo
    echo ROOT_LINK
    readlink /proc/$pid/root
    echo ROOT_IDENTITIES
    stat -Lc '%d:%i' /proc/$pid/root /var/tmp/recomputer-omarchy-20261209/rootfs
    echo LOG_TAIL
    tail -2 /mnt/d/rk3576/Omarchy/artifacts/2026-12-09-omarchy-prototype/logs/rootfs-install.txt
fi
