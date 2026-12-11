#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
work=/var/tmp/recomputer-omarchy-integrated-20261209
test "$(cat "$work/task-id")" = recomputer-omarchy-integrated-20261209
python "$base/tools/omarchy/import_integrated_cache.py"
# Last lexical drop-in wins over the upstream busybox/encryption/KMS baseline.
# Apply BEFORE installation hooks can rebuild an initramfs.
install -Dm644 "$base/tools/omarchy/mkinitcpio-rk3576.conf" \
 "$work/rootfs/etc/mkinitcpio.conf.d/zz-recomputer-rk3576.conf"
bash "$base/tools/omarchy/run_integrated_guest.sh" install
touch "$work/core-packages-installed"
