#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
work=/var/tmp/recomputer-omarchy-live-20261210
out="$base/artifacts/2026-12-10-omarchy-live"
test "$(cat "$work/task-id")" = recomputer-omarchy-live-20261210
test -f "$work/configured-live"
if [[ ! -e /proc/sys/fs/binfmt_misc/register ]]; then
    mount -t binfmt_misc binfmt_misc /proc/sys/fs/binfmt_misc
fi
if [[ ! -e /proc/sys/fs/binfmt_misc/qemu-aarch64 ]]; then
    cat /usr/lib/binfmt.d/qemu-aarch64-static.conf >/proc/sys/fs/binfmt_misc/register
fi
systemd-nspawn --quiet --settings=no --register=no --as-pid2 --console=pipe \
    --private-network --resolv-conf=off --directory="$work/rootfs" \
    --setenv=QEMU_CPU=cortex-a72 --bind="$out:/run/live-output" \
    /bin/bash -se <<'GUEST'
set -euo pipefail
recomputer-rebuild-initramfs >/run/live-output/logs/live-initramfs-build.txt 2>&1
lsinitcpio /boot/initramfs-rk3576.img >/run/live-output/logs/live-initramfs-files.txt
grep -q '/panfrost.ko' /run/live-output/logs/live-initramfs-files.txt
! grep -Eq 'omarchy-restore|omarchy-snapshot-overlay' /run/live-output/logs/live-initramfs-files.txt
visudo -c >/run/live-output/logs/live-sudoers-check.txt 2>&1
pacman -Dk >/run/live-output/logs/live-package-database-check.txt 2>&1
Hyprland --version >/run/live-output/logs/live-hyprland-version.txt
GUEST
python3 - "$work/rootfs" <<'PY'
from pathlib import Path
import sys
r = Path(sys.argv[1])
assert r.resolve() == Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
assert not any((r/'home').iterdir())
assert not list((r/'etc/ssh').glob('ssh_host_*'))
assert not list((r/'etc/NetworkManager/system-connections').glob('*'))
assert not (r/'etc/machine-id').read_bytes()
assert not list((r/'etc/pacman.d/gnupg').iterdir())
for row in (r/'etc/shadow').read_text().splitlines():
    assert not row.split(':')[1] or row.split(':')[1].startswith(('!', '*'))
assert 'nativecheck' not in (r/'etc/passwd').read_text()
PY
touch "$work/rootfs-finalized"
echo LIVE_ROOTFS_READY_FOR_IMAGE
