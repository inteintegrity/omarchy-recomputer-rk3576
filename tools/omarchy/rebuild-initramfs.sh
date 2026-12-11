#!/usr/bin/env bash
set -euo pipefail
release=6.1.172-vendor-rk35xx
test -d "/usr/lib/modules/$release"
depmod -a "$release"
mkinitcpio -k "$release" -c /etc/mkinitcpio-rk3576.conf -g /boot/initramfs-rk3576.img
mkimage -A arm64 -O linux -T ramdisk -C gzip -a 0 -e 0 \
    -n 'Arch ARM RK3576 bringup' -d /boot/initramfs-rk3576.img /boot/uInitrd
