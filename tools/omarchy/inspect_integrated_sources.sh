#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
work=/var/tmp/recomputer-omarchy-integrated-20261209
out=$base/artifacts/2026-12-09-omarchy-integrated
test "$(cat "$work/task-id")" = recomputer-omarchy-integrated-20261209
tar -xzf "$out/sources/omarchy-source.tar.gz" --strip-components=1 -C "$work/source"
for repo in omarchy core extra alarm; do
 bsdtar -cf "$out/sources/$repo.metadata.tar" @"$out/sources/$repo.db"
 cp "$out/sources/$repo.db" "$work/rootfs/var/lib/pacman/sync/$repo.db"
done
cd "$work/source"
find install -maxdepth 2 -type f | sort
printf '\n--- SESSION / OWNER / HOOK ENTRY POINTS ---\n'
rg -n 'first-run|uwsm|greetd|setup-user|setup-system|setup-boot' install/session* install/config* bin/omarchy-user-setup* default/greetd* default/libalpm/hooks/* 2>/dev/null || true
printf '\n--- KEY FINGERPRINTS ---\n'
gpg --show-keys --with-colons "$out/sources/omarchy.gpg" | awk -F: '$1=="fpr" {print $10}'
