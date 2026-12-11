#!/usr/bin/env bash
# Read-only inventory. This helper never loads a module or changes power state.
set -u
printf 'KERNEL\n'; uname -a
printf '\nBOOT ARGUMENTS\n'; cat /proc/cmdline
printf '\nGPU MODULE\n'; lsmod | grep -E 'panfrost|mali' || true
printf '\nGPU DRIVER\n'
if test -L /sys/bus/platform/devices/27800000.gpu/driver; then
    readlink -f /sys/bus/platform/devices/27800000.gpu/driver
else
    printf 'UNBOUND\n'
fi
printf '\nDRM DEVICE DRIVERS\n'
for path in /sys/class/drm/renderD*/device/driver; do
    test -e "$path" || continue
    printf '%s -> ' "$path"; readlink -f "$path"
done
printf '\nVENDOR MODULE METADATA\n'; modinfo -F vermagic panfrost 2>/dev/null || true
printf '\nNOTE: No driver was loaded by this helper. Hardware rendering requires a separate test.\n'
