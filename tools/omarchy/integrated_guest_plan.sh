#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C QEMU_CPU=cortex-a72
test "$(uname -m)" = aarch64
pacman-key --init >/run/integrated-output/keyring-init.log 2>&1
pacman-key --populate archlinuxarm >/run/integrated-output/keyring-populate.log 2>&1
pacman-key --add /run/integrated-output/sources/omarchy.gpg
for key in 40DFB630FF42BCFFB047046CF0134EE680CAC571 0C370F6E842C95CE724A651F8421F6BC798B6132; do
 pacman-key --lsign-key "$key"
done
mapfile -t targets </run/omarchy-tools/integrated-targets.txt
pacman -Sup --noconfirm --needed --print-format '%l' "${targets[@]}" >/run/integrated-output/download-plan.urls
