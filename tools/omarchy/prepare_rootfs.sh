#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/usr/sbin:/bin:/sbin
base=/mnt/d/rk3576/Omarchy
out="$base/artifacts/2026-12-09-omarchy-prototype"
work=/var/tmp/recomputer-omarchy-20261209
root="$work/rootfs"
cache="$out/downloads"
mkdir -p "$work" "$out/logs" "$work/gnupg"
chmod 0700 "$work/gnupg"
if [[ -f "$work/task-id" ]]; then
    grep -qx 'recomputer-rk3576-vendor-offline-20261209' "$work/task-id"
else
    printf '%s\n' recomputer-rk3576-vendor-offline-20261209 >"$work/task-id"
fi
gpg --homedir "$work/gnupg" --batch --with-colons --import-options show-only --import "$cache/archlinuxarm-build-key.asc" >"$out/logs/rootfs-key-info.txt" 2>"$out/logs/rootfs-key-info.stderr.txt"
grep -q '^fpr:::::::::68B3537F39A313B3E574D06777193F152BDBE6A6:' "$out/logs/rootfs-key-info.txt"
gpg --homedir "$work/gnupg" --batch --import "$cache/archlinuxarm-build-key.asc" >"$out/logs/rootfs-key-import.txt" 2>&1
gpg --homedir "$work/gnupg" --batch --status-fd 1 --verify "$cache/ArchLinuxARM-aarch64-latest.tar.gz.sig" "$cache/ArchLinuxARM-aarch64-latest.tar.gz" >"$out/logs/rootfs-signature-status.txt" 2>"$out/logs/rootfs-signature.txt"
grep -q '^\[GNUPG:\] VALIDSIG ' "$out/logs/rootfs-signature-status.txt"
python3 - "$out" <<'PY'
from pathlib import Path
import json,sys
p=Path(sys.argv[1]);m=json.loads((p/'rootfs-source.json').read_text())
s=(p/'logs/rootfs-signature-status.txt').read_text()
assert '68B3537F39A313B3E574D06777193F152BDBE6A6' in s
m.update(signature_verified=True,expected_signing_fingerprint='68B3537F39A313B3E574D06777193F152BDBE6A6')
(p/'rootfs-source.json').write_text(json.dumps(m,indent=2))
PY
echo ROOTFS_SIGNATURE_VERIFIED
if [[ ! -f "$work/extraction-complete" ]]; then
    mkdir -p "$root"
    if [[ -n "$(find "$root" -mindepth 1 -maxdepth 1 -print -quit)" ]]; then
        echo 'Rootfs directory is not empty without its completion marker; refusing overwrite.' >&2; exit 1
    fi
    bsdtar --numeric-owner --acls --xattrs -xpf "$cache/ArchLinuxARM-aarch64-latest.tar.gz" -C "$root"
    touch "$work/extraction-complete"
fi
python3 - "$out" "$root" <<'PY'
import json,sys
from pathlib import Path
out=Path(sys.argv[1]);root=Path(sys.argv[2])
assert (root/'usr/bin/pacman').is_file()
(out/'work-state.json').write_text(json.dumps({'distro':'archlinux','work':'/var/tmp/recomputer-omarchy-20261209','rootfs':str(root),'rootfs_unix_filesystem':True,'source_signature_verified':True,'board_accessed':False},indent=2))
PY
echo ROOTFS_EXTRACTED
QEMU_CPU=cortex-a53 chroot "$root" /usr/bin/true
QEMU_CPU=cortex-a72 chroot "$root" /usr/bin/true
QEMU_CPU=cortex-a72 chroot "$root" /usr/bin/uname -m
QEMU_CPU=cortex-a72 chroot "$root" /usr/bin/pacman --version | head -4
echo ARM_BASE_USERSPACE_SMOKE_PASSED
