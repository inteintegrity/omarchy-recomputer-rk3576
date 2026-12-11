#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C QEMU_CPU=cortex-a72
test "${container:-}" = systemd-nspawn
test "$(uname -m)" = aarch64
# nspawn's non-booted /run lacks the lock directory the official scriptlet needs.
install -d -m0755 /run/lock
mapfile -t targets </run/omarchy-tools/integrated-targets.txt
# No real service starts: this is nspawn with a shell, not systemd PID 1.
pacman -Su --needed --noconfirm --cachedir /run/pacman-cache "${targets[@]}" \
  > /run/integrated-output/package-install.log 2>&1
pacman -Q >/run/integrated-output/installed-packages.txt
pacman -Qkk linux-recomputer-rk3576-vendor firmware-recomputer-rk3576-vendor \
 > /run/integrated-output/bsp-package-integrity.txt 2>&1
echo OMARCHY_CORE_PACKAGES_INSTALLED
