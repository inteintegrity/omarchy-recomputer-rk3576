#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C QEMU_CPU=cortex-a72 QT_QPA_PLATFORM=offscreen
test "${container:-}" = systemd-nspawn
out=/run/integrated-output
install -d -m0755 /run/lock
# Re-run the unmodified installed package's real post_install after supplying
# the standard /run/lock directory omitted by shell-only nspawn.
source /var/lib/pacman/local/omarchy-settings-4.6.0-1/install
post_install >"$out/settings-post-install-recovery.log" 2>&1
test ! -e /run/omarchy-sudo-passwordless-package-removing
! compgen -G '/etc/sudoers.d/99-omarchy-nopasswd-*' >/dev/null
visudo -c >"$out/logs/sudoers-validation.txt" 2>&1
Hyprland --version >"$out/logs/hyprland-version.txt" 2>&1
Hyprland --help >"$out/logs/hyprland-help.txt" 2>&1
quickshell --version >"$out/logs/quickshell-version.txt" 2>&1
foot --version >"$out/logs/foot-version.txt" 2>&1
NetworkManager --version >"$out/logs/networkmanager-version.txt" 2>&1
fcitx5 --version >"$out/logs/fcitx5-version.txt" 2>&1
for binary in /usr/bin/Hyprland /usr/bin/quickshell /usr/bin/foot /usr/bin/NetworkManager /usr/bin/fcitx5; do
 ldd "$binary" >>"$out/logs/shared-library-check.txt" 2>&1
done
! grep -q 'not found' "$out/logs/shared-library-check.txt"
modinfo -k 6.1.172-vendor-rk35xx -F vermagic panfrost | grep -q '^6.1.172-vendor-rk35xx '
recomputer-rebuild-initramfs >"$out/logs/integrated-initramfs.txt" 2>&1
lsinitcpio /boot/initramfs-rk3576.img >"$out/logs/initramfs-files.txt"
! grep -Eq '/panfrost[.]ko|omarchy-splash|omarchy-restore|omarchy-snapshot-overlay' "$out/logs/initramfs-files.txt"
pacman -Dk >"$out/logs/pacman-local-database-check.txt" 2>&1
pacman -Qkk linux-recomputer-rk3576-vendor firmware-recomputer-rk3576-vendor \
 >"$out/bsp-package-integrity.txt" 2>&1
# Exercise the real transaction hook: it must abort BEFORE reinstalling settings.
package=$(find /run/pacman-cache -maxdepth 1 -name 'omarchy-settings-4.6.0-1-aarch64.pkg.tar.*' ! -name '*.sig' | head -1)
test -n "$package"
if pacman -U --noconfirm "$package" >"$out/logs/prototype-upgrade-denied.txt" 2>&1; then
 echo 'Prototype package update guard did not stop a transaction' >&2; exit 1
fi
grep -q 'needs a reviewed board-specific rebuild' "$out/logs/prototype-upgrade-denied.txt"
for command in /usr/local/bin/omarchy-update /usr/local/bin/omarchy-system-factory-reset /usr/local/bin/omarchy-boot-switch /usr/local/bin/recomputer-start-omarchy; do
 if "$command" >>"$out/logs/unsafe-operation-denials.txt" 2>&1; then exit 1; fi
done
echo ARM_CORE_BINARIES_INITRAMFS_AND_UPDATE_GUARDS_PASSED
