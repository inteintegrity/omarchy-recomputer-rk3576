#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
work=/var/tmp/recomputer-omarchy-integrated-20261209
old=/var/tmp/recomputer-omarchy-20261209
test "$(cat "$old/task-id")" = recomputer-rk3576-vendor-offline-20261209
test ! -e "$work"
install -d -m0755 "$work"
printf '%s\n' recomputer-omarchy-integrated-20261209 >"$work/task-id"
cp -a --reflink=auto "$old/rootfs" "$work/rootfs"
install -d "$work/package-cache" "$work/source"
echo INTEGRATION_ROOT_CLONED
