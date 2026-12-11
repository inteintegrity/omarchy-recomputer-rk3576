#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
base=/mnt/d/rk3576/Omarchy
out="$base/artifacts/2026-12-09-omarchy-prototype"
work=/var/tmp/recomputer-omarchy-20261209
grep -qx recomputer-rk3576-vendor-offline-20261209 "$work/task-id"
test -f "$work/extraction-complete"
if [[ -f "$work/packages-installed" ]]; then
    echo 'ARM package stage already completed.'
    exit 0
fi
test -f "$out/packages/linux-recomputer-rk3576-vendor-6.1.172-2-aarch64.pkg.tar.zst"
test -f "$out/packages/firmware-recomputer-rk3576-vendor-6.1.172-1-aarch64.pkg.tar.zst"
# WSL's resolv.conf is a symlink outside the guest. Bind its resolved file
# temporarily; never copy that host-only symlink or resolver into the image.
if [[ -L "$work/rootfs/etc/resolv.conf" ]]; then rm "$work/rootfs/etc/resolv.conf"; fi
touch "$work/rootfs/etc/resolv.conf"
host_resolver=$(readlink -f /etc/resolv.conf)
test -f "$host_resolver"
cache_bind=()
if [[ -f "$out/download-cache.json" ]]; then
    python3 "$base/tools/omarchy/import_package_cache.py"
    cache_bind=(--bind="$work/package-cache:/run/pacman-cache")
fi
systemd-nspawn --quiet --settings=no --register=no --as-pid2 --console=pipe --resolv-conf=off \
    --directory="$work/rootfs" --setenv=QEMU_CPU=cortex-a72 \
    --bind-ro="$host_resolver:/etc/resolv.conf" \
    --bind-ro="$base/tools/omarchy:/run/omarchy-tools" \
    --bind="$out:/run/prototype-output" \
    "${cache_bind[@]}" \
    /bin/bash /run/omarchy-tools/guest_install.sh 2>&1 | tee "$out/logs/rootfs-install.txt"
touch "$work/packages-installed"
