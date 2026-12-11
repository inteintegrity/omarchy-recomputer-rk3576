#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C QEMU_CPU=cortex-a72
test "${container:-}" = systemd-nspawn
test -f /etc/recomputer-omarchy.json
python /run/omarchy-tools/test_guest_owner.py
/usr/bin/omarchy-system-login --reset
