#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
printf 'HOST_ID\n'
id
printf 'PATH=%s\n' "$PATH"
printf 'TOOLS\n'
for binary in pacman dtc fdtoverlay fdtget fdtput bsdtar qemu-aarch64-static qemu-aarch64 systemd-nspawn mkimage mkfs.ext4 sfdisk depmod unshare curl gpg python3 zstd; do
    command -v "$binary" || true
done
printf 'BINFMT\n'
cat /proc/sys/fs/binfmt_misc/qemu-aarch64 2>/dev/null || true
printf 'BUILD_CACHE\n'
find /home/builder/omarchy-work /root/omarchy-work -maxdepth 3 -type f \( -iname '*aarch64*.tar*' -o -iname '*rootfs*.tar*' -o -iname '*dtc*' \) -printf '%p %s bytes\n' 2>/dev/null | head -30 || true
printf 'ROOTSPACE\n'
df -h / /mnt/d
