#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
test "$(uname -m)" = aarch64
test -f /run/omarchy-tools/guest_install.sh
out=/run/prototype-output
echo 'ARM_PACKAGE_STAGE keyring'
pacman-key --init >"$out/logs/pacman-key-init.txt" 2>&1
pacman-key --populate archlinuxarm >"$out/logs/pacman-key-populate.txt" 2>&1
cat >/etc/pacman.conf <<'EOF'
[options]
Architecture = aarch64
CheckSpace
ParallelDownloads = 5
SigLevel = Required DatabaseOptional
LocalFileSigLevel = Optional
[core]
Server = https://arm-stable-mirror.omarchy.org/$arch/$repo
[extra]
Server = https://arm-stable-mirror.omarchy.org/$arch/$repo
[alarm]
Server = https://arm-stable-mirror.omarchy.org/$arch/$repo
EOF
if pacman -Q linux-aarch64 >/dev/null 2>&1; then
    pacman -R --noconfirm linux-aarch64
fi
if test -f "$out/download-cache.json"; then
    echo 'ARM_PACKAGE_STAGE using fully verified host download cache'
    pacman -Su --cachedir /run/pacman-cache --noconfirm --needed sudo openssh python mkinitcpio kmod uboot-tools \
        mesa mesa-utils libdrm hyprland foot uwsm
else
    pacman -Sy --noconfirm --needed archlinuxarm-keyring
    pacman-key --populate archlinuxarm >"$out/logs/pacman-key-updated.txt" 2>&1
    echo 'ARM_PACKAGE_STAGE complete base upgrade and minimal graphics tools'
    pacman -Syu --noconfirm --needed sudo openssh python mkinitcpio kmod uboot-tools \
        mesa mesa-utils libdrm hyprland foot uwsm
fi
echo 'ARM_PACKAGE_STAGE local matched BSP'
pacman -U --noconfirm /run/prototype-output/packages/firmware-recomputer-rk3576-vendor-6.1.172-1-aarch64.pkg.tar.zst \
    /run/prototype-output/packages/linux-recomputer-rk3576-vendor-6.1.172-2-aarch64.pkg.tar.zst
pacman -Q >"$out/installed-packages.txt"
echo 'ARM_PACKAGE_STAGE_DONE'
