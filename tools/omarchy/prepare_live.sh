#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
work=/var/tmp/recomputer-omarchy-live-20261210
out="$base/artifacts/2026-12-10-omarchy-live"
test ! -e "$work"
install -d "$work" "$out/logs"
printf '%s\n' recomputer-omarchy-live-20261210 >"$work/task-id"
cp -a --reflink=auto /var/tmp/recomputer-omarchy-integrated-20261209/rootfs "$work/rootfs"
tar --numeric-owner --acls --xattrs -C "$work/rootfs" -cpf - . | gzip -1 >"$out/omarchy-native-test-rootfs.tar.gz.partial"
mv "$out/omarchy-native-test-rootfs.tar.gz.partial" "$out/omarchy-native-test-rootfs.tar.gz"
sha256sum "$out/omarchy-native-test-rootfs.tar.gz" >"$out/native-rootfs.sha256"
cat "$out/native-rootfs.sha256"
