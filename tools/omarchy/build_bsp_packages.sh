#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
base=/mnt/d/rk3576/Omarchy
out="$base/artifacts/2026-12-09-omarchy-prototype"
work=/var/tmp/recomputer-omarchy-20261209
grep -qx recomputer-rk3576-vendor-offline-20261209 "$work/task-id"
command -v makepkg
command -v fakeroot
id builder
mkdir -p "$work/package-builds" "$out/packages" "$out/logs"
chown builder:builder "$work/package-builds"
for name in linux-recomputer-rk3576-vendor firmware-recomputer-rk3576-vendor; do
    directory="$work/package-builds/$name"
    if [[ ! -f "$directory/PKGBUILD" ]]; then
        install -d -o builder -g builder "$directory"
        cp "$out/package-recipes/$name/"* "$directory/"
        chown builder:builder "$directory/"*
    fi
    cp "$out/package-recipes/$name/PKGBUILD" "$directory/PKGBUILD"
    chown builder:builder "$directory/PKGBUILD"
    if [[ "$name" == linux-recomputer-rk3576-vendor ]]; then release=2; else release=1; fi
    if [[ -f "$out/packages/$name-6.1.172-$release-aarch64.pkg.tar.zst" ]]; then
        echo "Verified recipe already packaged: $name release $release"
        continue
    fi
    # Packaging already-verified ARM binaries; no target compilation or host dependency installation.
    (cd "$directory" && runuser -u builder -- env PKGDEST="$out/packages" \
        makepkg --config "$base/tools/omarchy/makepkg-aarch64.conf" --nodeps --noconfirm) \
        2>&1 | tee "$out/logs/package-$name.txt"
done
