#!/usr/bin/env bash
set -euo pipefail
root=/var/tmp/recomputer-omarchy-20261209/rootfs
out=/mnt/d/rk3576/Omarchy/artifacts/2026-12-09-omarchy-prototype
test -f /var/tmp/recomputer-omarchy-20261209/rootfs-finalized
systemd-analyze --man=no --root="$root" verify recomputer-firstboot.service recomputer-ssh-hostkeys.service sshd.service \
    >"$out/logs/systemd-unit-verification.txt" 2>&1
printf '{"passed":true,"scope":"unit syntax and dependencies","manual_pages_checked":false,"hardware_boot_tested":false}\n' >"$out/systemd-unit-verification.json"
echo SYSTEMD_STATIC_UNIT_VERIFICATION_PASSED
