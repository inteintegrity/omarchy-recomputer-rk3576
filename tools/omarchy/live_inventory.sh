#!/usr/bin/env bash
# Read-only board baseline before selecting a BSP for the Omarchy image.
set -u
export LC_ALL=C
section() { printf '\n=== %s ===\n' "$1"; }
section identity
date -u --iso-8601=seconds
uname -a
cat /etc/armbian-release /etc/os-release 2>/dev/null
tr '\0' '\n' </proc/device-tree/model
cat /proc/sys/kernel/random/boot_id /proc/cmdline
section storage
lsblk -o NAME,SIZE,TYPE,FSTYPE,UUID,MOUNTPOINTS
findmnt /
findmnt /boot
df -h / /boot /tmp
cat /etc/fstab
section boot
cat /boot/armbianEnv.txt 2>/dev/null
ls -la /boot
for item in /boot/Image /boot/boot.scr /boot/boot.cmd /sys/firmware/fdt; do
    test ! -f "$item" || sha256sum "$item"
done
section graphics
lsmod | grep -E 'panfrost|panthor|mali|drm|rockchip' || true
ls -l /dev/dri /sys/class/drm 2>/dev/null
for item in /sys/class/drm/renderD*/device/driver /sys/bus/platform/devices/27800000.gpu/driver; do
    test ! -L "$item" || readlink -f "$item"
done
for module in panfrost panthor mali; do
    modinfo -F filename "$module" 2>/dev/null || true
    modinfo -F vermagic "$module" 2>/dev/null || true
done
for item in /sys/class/drm/card*-*/status /sys/class/drm/card*-*/modes; do
    test ! -f "$item" || { printf '%s\n' "$item"; cat "$item"; }
done
section graphics_environment
ps -eo user,pid,args | grep -E 'Xorg|Xwayland|gnome-shell|kwin|Hyprland|lightdm|gdm|sddm' | grep -v grep || true
loginctl list-sessions --no-pager
for command in glxinfo eglinfo modetest weston dtc fdtoverlay python3 tar; do
    command -v "$command" || true
done
section kernel_log
dmesg --color=never | grep -Ei 'gpu|panfrost|panthor|mali|drm|firmware|failed|error|regulator' | tail -160
section services
systemctl --failed --no-pager
section kernel_packages
dpkg-query -W 'linux-image*' 'linux-dtb*' 'linux-u-boot*' '*mesa*' 2>/dev/null || true
section networking
ip -brief address
ip route
printf '\nREAD_ONLY_INVENTORY_FINISHED\n'
