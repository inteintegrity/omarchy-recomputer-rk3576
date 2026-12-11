#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
work=/media/root-rw/omarchy-live-20261210
root="$work/rootfs"
test "$(cat "$work/task-id")" = recomputer-omarchy-live-20261210
test -d "$root/home/nativecheck"
test -S /run/user/1000/wayland-0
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
touch "$root/run/user/1000/parent-wayland"
mount --bind /run/user/1000/wayland-0 "$root/run/user/1000/parent-wayland"
chroot "$root" runuser -u nativecheck -- env \
    HOME=/home/nativecheck USER=nativecheck LOGNAME=nativecheck \
    XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=parent-wayland \
    OMARCHY_PATH=/usr/share/omarchy HYPRLAND_NO_SD_NOTIFY=1 HYPRLAND_NO_SD_VARS=1 \
    dbus-run-session -- /bin/bash -se <<'GUEST'
set -euo pipefail
cd "$HOME"
mkdir -p "$HOME/native-test-logs"
out="$HOME/native-test-logs"
Hyprland --config "$HOME/.config/hypr/hyprland.lua" \
    >"$out/hyprland.log" 2>&1 &
compositor=$!
cleanup() {
    find "$XDG_RUNTIME_DIR/hypr" -name hyprland.log -exec cp '{}' "$out/hyprland-runtime.log" \; 2>/dev/null || true
    kill -TERM "$compositor" 2>/dev/null || true
    for step in $(seq 1 10); do
        kill -0 "$compositor" 2>/dev/null || break
        sleep 1
    done
    kill -KILL "$compositor" 2>/dev/null || true
    wait "$compositor" 2>/dev/null || true
}
trap cleanup EXIT
for step in $(seq 1 30); do
    socket=$(find "$XDG_RUNTIME_DIR" -maxdepth 1 -type s -name 'wayland-*' | head -1)
    test -z "$socket" || break
    kill -0 "$compositor"
    sleep 1
done
test -S "$socket"
export WAYLAND_DISPLAY=${socket##*/}
signature=$(find "$XDG_RUNTIME_DIR/hypr" -mindepth 1 -maxdepth 1 -type d | head -1)
export HYPRLAND_INSTANCE_SIGNATURE=${signature##*/}
hyprctl -j monitors >"$out/monitors.json"
hyprctl -j version >"$out/version.json"
hyprctl configerrors >"$out/configerrors.txt"
QT_QPA_PLATFORM=wayland QS_DISABLE_FILE_WATCHER=1 QS_DISABLE_CRASH_HANDLER=1 \
    quickshell -n -p "$OMARCHY_PATH/shell" >"$out/quickshell.log" 2>&1 &
shell=$!
foot --title='RK3576 Omarchy native test' sh -c \
    'printf "Omarchy 4.6.0 | RK3576\nNative ARM64 + Panfrost GPU\n"; uname -r; sleep 35' \
    >"$out/foot.log" 2>&1 &
terminal=$!
sleep 15
kill -0 "$compositor"
kill -0 "$shell"
kill -0 "$terminal"
hyprctl -j clients >"$out/clients.json"
hyprctl -j layers >"$out/layers.json"
timeout 8 grim "$out/desktop.png" >"$out/grim.log" 2>&1 || true
printf 'NATIVE_NESTED_HYPRLAND_QUICKSHELL_FOOT_RUNNING\n'
cat "$out/monitors.json" "$out/configerrors.txt"
kill -TERM "$shell" "$terminal" 2>/dev/null || true
wait "$shell" 2>/dev/null || true
wait "$terminal" 2>/dev/null || true
GUEST
NATIVE
echo NATIVE_NESTED_TEST_FINISHED
