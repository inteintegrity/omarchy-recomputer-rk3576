#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
out="$base/artifacts/2026-12-09-omarchy-prototype"
root=/var/tmp/recomputer-omarchy-20261209/rootfs
test -f /var/tmp/recomputer-omarchy-20261209/packages-installed
systemd-nspawn --quiet --settings=no --register=no --as-pid2 --console=pipe --private-network --resolv-conf=off \
    --directory="$root" --setenv=QEMU_CPU=cortex-a72 --bind="$out:/run/prototype-output" \
    /usr/bin/pacman -U --noconfirm /run/prototype-output/packages/linux-recomputer-rk3576-vendor-6.1.172-2-aarch64.pkg.tar.zst \
    2>&1 | tee "$out/logs/kernel-package-upgrade.txt"
