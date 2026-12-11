#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
base=/mnt/d/rk3576/Omarchy
out="$base/artifacts/2026-12-09-omarchy-prototype"
mkdir -p "$out/bsp/dtb/original" "$out/bsp/dtb/candidate" "$out/logs"
name=rk3576-recomputer-rk3576-devkit.dtb
cp "$base/../Deepin/artifacts/2026-12-03-rk3576/kernel-bundle/assets/$name" "$out/bsp/dtb/original/$name"
cp "$base/artifacts/2026-12-08-omarchy-research/rk3576-gpu-domain-supply-candidate.dts" "$out/bsp/gpu-domain-supply-candidate.dts"
dtc -@ -I dts -O dtb -o "$out/bsp/gpu-domain-supply-candidate.dtbo" "$out/bsp/gpu-domain-supply-candidate.dts" 2>"$out/logs/gpu-overlay-compile.txt"
fdtoverlay -i "$out/bsp/dtb/original/$name" -o "$out/bsp/dtb/candidate/$name" "$out/bsp/gpu-domain-supply-candidate.dtbo"
fdtget -t x "$out/bsp/dtb/candidate/$name" /power-management@27380000/power-controller gpu-supply
python3 "$base/tools/omarchy/verify_dtb_patch.py"
