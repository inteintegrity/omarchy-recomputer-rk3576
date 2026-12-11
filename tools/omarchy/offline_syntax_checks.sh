#!/usr/bin/env bash
set -euo pipefail
base=/mnt/d/rk3576/Omarchy
for file in "$base/tools/omarchy/"*.sh; do bash -n "$file"; done
python3 -m compileall -q "$base/tools/omarchy"
echo OFFLINE_SCRIPT_SYNTAX_PASSED
