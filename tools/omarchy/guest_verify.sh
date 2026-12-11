#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
test "$(uname -m)" = aarch64
out=/run/prototype-output
python3 /run/omarchy-tools/test_guest_owner.py
rm -f /etc/passwd- /etc/shadow- /etc/group- /etc/gshadow-
python3 --version
Hyprland --version >"$out/logs/hyprland-version.txt" 2>&1
foot --version >"$out/logs/foot-version.txt" 2>&1
modinfo -k 6.1.172-vendor-rk35xx -F vermagic panfrost | grep -q '^6.1.172-vendor-rk35xx '
recomputer-rebuild-initramfs >"$out/logs/final-initramfs.txt" 2>&1
pacman -Qkk linux-recomputer-rk3576-vendor >"$out/logs/kernel-package-integrity.txt" 2>&1
echo ARM_MINIMAL_GRAPHICS_BINARY_AND_BSP_CHECKS_PASSED
