#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
work=/var/tmp/recomputer-omarchy-live-20261210
out="$base/artifacts/2026-12-10-omarchy-live"
test "$(cat "$work/task-id")" = recomputer-omarchy-live-20261210
systemd-nspawn --quiet --settings=no --register=no --as-pid2 --console=pipe \
    --private-network --resolv-conf=off --directory="$work/rootfs" --setenv=QEMU_CPU=cortex-a72 \
    --bind-ro="$base/tools/omarchy:/run/omarchy-tools" --bind="$out:/run/integrated-output" \
    /bin/bash -se <<'GUEST'
set -euo pipefail
python /run/omarchy-tools/test_guest_owner.py
/usr/bin/omarchy-system-login --reset
rm -f /etc/passwd- /etc/shadow- /etc/group- /etc/gshadow-
GUEST
# Remove only firstboot-generated signing material from this task's root.
python3 - "$work/rootfs" <<'PY'
from pathlib import Path
import shutil,sys
r=Path(sys.argv[1]);assert r.resolve()==Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
p=r/'etc/pacman.d/gnupg';assert not p.is_symlink() and p.resolve().is_relative_to(r)
shutil.rmtree(p);p.mkdir(mode=0o700)
for name in ['var/log/recomputer-keyring.log','etc/machine-id','var/lib/recomputer-firstboot/keyring-ready','var/lib/recomputer-firstboot/user-setup.log']:
    p=r/name
    if name=='etc/machine-id':p.write_bytes(b'')
    else:p.unlink(missing_ok=True)
assert not any((r/'home').iterdir())
PY
echo UPDATED_IMAGE_OWNER_FLOW_PASSED_AND_IDENTITY_CLEARED
