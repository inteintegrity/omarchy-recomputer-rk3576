#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
pacman -Sup --noconfirm --needed --print-format '%l' sudo openssh python mkinitcpio kmod uboot-tools \
    mesa mesa-utils libdrm hyprland foot uwsm >/run/prototype-output/download-plan.urls
