#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
work=/var/tmp/recomputer-omarchy-integrated-20261209
out=$base/artifacts/2026-12-09-omarchy-integrated
test "$(cat "$work/task-id")" = recomputer-omarchy-integrated-20261209
if [[ ! -e /proc/sys/fs/binfmt_misc/register ]]; then
 mount -t binfmt_misc binfmt_misc /proc/sys/fs/binfmt_misc
fi
if [[ ! -e /proc/sys/fs/binfmt_misc/qemu-aarch64 ]]; then
 cat /usr/lib/binfmt.d/qemu-aarch64-static.conf >/proc/sys/fs/binfmt_misc/register
fi
case ${1:-} in
plan|install|verify|seedtest) stage=$1 ;;
*) echo 'Expected plan, install, verify, or seedtest' >&2; exit 2 ;;
esac
exec systemd-nspawn --quiet --settings=no --register=no --as-pid2 --console=pipe \
 --private-network --resolv-conf=off --directory="$work/rootfs" --setenv=QEMU_CPU=cortex-a72 \
 --bind-ro="$base/tools/omarchy:/run/omarchy-tools" \
 --bind="$out:/run/integrated-output" \
 --bind="$work/package-cache:/run/pacman-cache" \
 /bin/bash "/run/omarchy-tools/integrated_guest_$stage.sh"
