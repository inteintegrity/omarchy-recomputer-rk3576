#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
base=/mnt/d/rk3576/Omarchy
args=()
if [[ ${1:-} = --live ]]; then
 python3 -c 'import json; from pathlib import Path; base=Path("/mnt/d/rk3576/Omarchy/artifacts"); a=json.loads((base/"2026-12-10-gui-repair/function-audit.json").read_text()); v=json.loads((base/"2026-12-10-video-hwaccel/verification.json").read_text()); assert a["ready_for_core_desktop_image"] and a["audit_completed_before_image_rebuild"]; assert v["board_verified"] and v["hardware_decode_verified"] and v["mpv_playback_verified"]'
 out="$base/artifacts/2026-12-10-omarchy-live"
 work=/var/tmp/recomputer-omarchy-live-20261210
 token=recomputer-omarchy-live-20261210
 args=(--live)
elif [[ ${1:-} = --integrated ]]; then
 out="$base/artifacts/2026-12-09-omarchy-integrated"
 work=/var/tmp/recomputer-omarchy-integrated-20261209
 token=recomputer-omarchy-integrated-20261209
 args=(--integrated)
else
 test $# = 0
 out="$base/artifacts/2026-12-09-omarchy-prototype"
 work=/var/tmp/recomputer-omarchy-20261209
 token=recomputer-rk3576-vendor-offline-20261209
fi
grep -qx "$token" "$work/task-id"
test -f "$work/rootfs-finalized"
root="$work/rootfs"
parts="$work/partitions"
mkdir -p "$parts" "$out/logs"
test "$(realpath "$parts")" = "$work/partitions"
eval "$(python3 - "$out/layout.json" <<'PY'
import json,sys
p=json.load(open(sys.argv[1]))
for key in ['boot_uuid','root_uuid','boot_sectors','root_sectors']:
    print(key+'='+str(p[key]))
PY
)"
for name in boot root; do
    file="$parts/$name.ext4"
    test ! -b "$file" && test ! -L "$file"
    if [[ -e "$file" ]]; then test -f "$file"; rm -- "$file"; fi
done
truncate -s "$((boot_sectors*512))" "$parts/boot.ext4"
truncate -s "$((root_sectors*512))" "$parts/root.ext4"
# Only these task-owned regular image files may be formatted. No loop devices.
mkfs.ext4 -F -q -b 4096 -m 0 -L RKARCHBOOT -U "$boot_uuid" \
    -O '^64bit,^metadata_csum,^metadata_csum_seed,^orphan_file' \
    -E lazy_itable_init=0,lazy_journal_init=0 -d "$root/boot" "$parts/boot.ext4"
boot_stage="$work/boot-during-image-build"
test ! -e "$boot_stage" && test ! -L "$root/boot"
test "$(realpath "$root")" = "$work/rootfs"
if mountpoint -q "$root/boot"; then echo 'Boot directory unexpectedly mounted' >&2; exit 1; fi
mv "$root/boot" "$boot_stage"
mkdir "$root/boot"
restore_boot() { rmdir "$root/boot"; mv "$boot_stage" "$root/boot"; }
trap restore_boot EXIT
mkfs.ext4 -F -q -b 4096 -m 0 -L RKARCHROOT -U "$root_uuid" \
    -O '^metadata_csum_seed,^orphan_file' \
    -E lazy_itable_init=0,lazy_journal_init=0 -d "$root" "$parts/root.ext4"
restore_boot
trap - EXIT
e2fsck -fn "$parts/boot.ext4" >"$out/logs/boot-e2fsck.txt" 2>&1
e2fsck -fn "$parts/root.ext4" >"$out/logs/root-e2fsck.txt" 2>&1
blkid -p "$parts/boot.ext4" "$parts/root.ext4" >"$out/logs/filesystem-identities.txt"
test "$(blkid -p -s UUID -o value "$parts/boot.ext4")" = "$boot_uuid"
test "$(blkid -p -s UUID -o value "$parts/root.ext4")" = "$root_uuid"
echo IMAGE_FILESYSTEMS_CHECKED
python3 "$base/tools/omarchy/assemble_image.py" "${args[@]}"
