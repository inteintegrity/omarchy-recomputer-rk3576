#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
base=/mnt/d/rk3576/Omarchy
out="$base/artifacts/2026-12-09-omarchy-prototype"
work=/var/tmp/recomputer-omarchy-20261209
python3 "$base/tools/omarchy/configure_rootfs.py"
systemd-nspawn --quiet --settings=no --register=no --as-pid2 --console=pipe --private-network --resolv-conf=off \
    --directory="$work/rootfs" --setenv=QEMU_CPU=cortex-a72 \
    --bind-ro="$base/tools/omarchy:/run/omarchy-tools" \
    --bind="$out:/run/prototype-output" \
    /bin/bash /run/omarchy-tools/guest_verify.sh 2>&1 | tee "$out/logs/rootfs-runtime-checks.txt"
python3 "$base/tools/omarchy/finalize_rootfs.py"
