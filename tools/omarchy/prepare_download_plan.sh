#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
out="$base/artifacts/2026-12-09-omarchy-prototype"
root=/var/tmp/recomputer-omarchy-20261209/rootfs
test ! -f "$root/var/lib/pacman/db.lck"
systemd-nspawn --quiet --settings=no --register=no --as-pid2 --console=pipe --private-network --resolv-conf=off \
    --directory="$root" --setenv=QEMU_CPU=cortex-a72 \
    --bind-ro="$base/tools/omarchy:/run/omarchy-tools" --bind="$out:/run/prototype-output" \
    /bin/bash /run/omarchy-tools/guest_download_plan.sh
python3 "$base/tools/omarchy/build_download_plan.py"
python3 "$base/tools/omarchy/freeze_repo_state.py"
