#!/usr/bin/env bash
# Extract and test only the task-owned Arch tree. Do not alter the host boot.
set -euo pipefail
export LC_ALL=C
work=/media/root-rw/omarchy-live-20261210
root="$work/rootfs"
test "$(cat "$work/task-id")" = recomputer-omarchy-live-20261210
test "$(uname -r)" = 6.1.172-vendor-rk35xx
test "$(sha256sum "$work/omarchy-native-test-rootfs.tar.gz" | cut -d' ' -f1)" = 79126d26706f3e36f2563768a4a5b609712f5e82d1a4c129e81c3f498013ddd1
test ! -e "$root"
install -d -m0755 "$root" "$work/logs"
tar --numeric-owner --acls --xattrs -xzpf "$work/omarchy-native-test-rootfs.tar.gz" -C "$root"
printf '%s\n' NATIVE_ROOTFS_EXTRACTED
# Enter a private mount namespace: test mounts never propagate onto Armbian.
unshare --mount --propagation private bash -se <<'NATIVE'
set -euo pipefail
work=/media/root-rw/omarchy-live-20261210
root="$work/rootfs"
mount --rbind /dev "$root/dev"
mount --make-rslave "$root/dev"
mount -t proc proc "$root/proc"
mount --rbind /sys "$root/sys"
mount --make-rslave "$root/sys"
mount -t tmpfs -o mode=0755 tmpfs "$root/run"
install -d -m0700 "$root/run/user/1000"
chown 1000:1000 "$root/run/user/1000"
chroot "$root" /bin/bash -se <<'GUEST'
export LC_ALL=C
uname -a
pacman -Q omarchy omarchy-settings hyprland aquamarine mesa quickshell
Hyprland --version
quickshell --version
for binary in /usr/bin/Hyprland /usr/bin/quickshell; do
    ldd "$binary"
done
useradd -m -u 1000 -G wheel,audio,video,render -s /bin/bash nativecheck
runuser -u nativecheck -- env HOME=/home/nativecheck USER=nativecheck LOGNAME=nativecheck \
    XDG_RUNTIME_DIR=/run/user/1000 /usr/local/bin/recomputer-omarchy-user-setup
runuser -u nativecheck -- env HOME=/home/nativecheck XDG_RUNTIME_DIR=/run/user/1000 \
    OMARCHY_PATH=/usr/share/omarchy Hyprland --verify-config -c /home/nativecheck/.config/hypr/hyprland.lua
runuser -u nativecheck -- env HOME=/home/nativecheck XDG_RUNTIME_DIR=/run/user/1000 \
    EGL_PLATFORM=surfaceless eglinfo -B >/var/tmp/recomputer-native-eglinfo.txt 2>&1 || true
grep -q 'renderer: Mali-G52' /var/tmp/recomputer-native-eglinfo.txt
head -100 /var/tmp/recomputer-native-eglinfo.txt
GUEST
NATIVE
echo NATIVE_USER_AND_EGL_CHECKS_FINISHED
