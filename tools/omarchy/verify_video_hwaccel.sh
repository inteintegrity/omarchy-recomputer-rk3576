#!/usr/bin/env bash
# Board-side verification for the RK3576 hardware video decode stack.
# Run as the desktop user (seeed) with the independent prefix already built.
set -uo pipefail

PREFIX=${PREFIX:-$HOME/video-hw-20261210/prefix}
WORK=${WORK:-$HOME/video-hw-20261210}
MEDIA=$WORK/tests/media
LOGS=$WORK/tests/logs
FF=$PREFIX/bin/ffmpeg
FFPROBE=$PREFIX/bin/ffprobe
SYSFF=/usr/bin/ffmpeg
MPV=/usr/bin/mpv

export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/1000}
export WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-wayland-1}
if [[ -z ${HYPRLAND_INSTANCE_SIGNATURE:-} ]]; then
  runtime_dir=$(find /run/user/1000/hypr -mindepth 1 -maxdepth 1 -type d 2>/dev/null | head -1)
  [[ -n $runtime_dir ]] && export HYPRLAND_INSTANCE_SIGNATURE=$(basename "$runtime_dir")
fi

mkdir -p "$MEDIA" "$LOGS"

echo "== environment =="
echo "prefix=$PREFIX"
echo "kernel=$(uname -r)"
echo "user=$(id -un) groups=$(id -Gn)"
"$FF" -hide_banner -version | head -2
echo

echo "== rkmpp codecs =="
"$FF" -hide_banner -codecs 2>/dev/null | grep -E "_(rkmpp|rkrga)" | head -20
echo "== hwaccels =="
"$FF" -hide_banner -hwaccels 2>/dev/null
echo

gen() {
  local name=$1; shift
  if [[ -s $MEDIA/$name ]]; then
    echo "media exists: $name"
    return 0
  fi
  echo "generating $name"
  "$SYSFF" -hide_banner -y "$@" "$MEDIA/$name" >"$LOGS/gen_$name.log" 2>&1
}

gen h264_1080p.mp4 -f lavfi -i testsrc2=size=1920x1080:rate=30 \
  -f lavfi -i sine=frequency=1000:sample_rate=48000 -t 6 \
  -c:v libx264 -preset ultrafast -crf 30 -pix_fmt yuv420p \
  -c:a aac -b:a 96k -shortest
gen hevc_1080p.mp4 -f lavfi -i testsrc2=size=1920x1080:rate=30 \
  -f lavfi -i sine=frequency=1000:sample_rate=48000 -t 6 \
  -c:v libx265 -preset ultrafast -crf 30 -pix_fmt yuv420p -tag:v hvc1 \
  -c:a aac -b:a 96k -shortest
gen hevc_4k.mp4 -f lavfi -i testsrc2=size=3840x2160:rate=30 -t 5 \
  -c:v libx265 -preset ultrafast -crf 32 -pix_fmt yuv420p -tag:v hvc1
gen hevc_10bit_1080p.mp4 -f lavfi -i testsrc2=size=1920x1080:rate=30 -t 5 \
  -c:v libx265 -preset ultrafast -crf 32 -pix_fmt yuv420p10le -tag:v hvc1
echo

TIMEFORMAT='TIME wall=%R user=%U sys=%S'
run_decode() {
  local name=$1 decoder=$2 file=$3
  local log=$LOGS/decode_${name}.log tlog=$LOGS/decode_${name}.time
  { time "$FF" -hide_banner -v verbose -c:v "$decoder" -i "$MEDIA/$file" -f null - >"$log" 2>&1; } 2>"$tlog"
  local rc=$?
  local dec_line
  dec_line=$(grep -m1 -E "\((${decoder}_rkmpp|${decoder})" "$log" || true)
  [[ -z $dec_line ]] && dec_line=$(grep -m1 -E "\(h264_rkmpp|\(hevc_rkmpp" "$log" || true)
  printf 'DECODE %-24s rc=%s %s %s\n' "$name" "$rc" "$(cat "$tlog")" "$dec_line"
}

run_hwaccel() {
  local name=$1 file=$2
  local log=$LOGS/hwaccel_${name}.log tlog=$LOGS/hwaccel_${name}.time
  { time "$FF" -hide_banner -v verbose -hwaccel rkmpp -i "$MEDIA/$file" -f null - >"$log" 2>&1; } 2>"$tlog"
  local rc=$?
  printf 'HWACCEL %-22s rc=%s %s %s\n' "$name" "$rc" "$(cat "$tlog")" \
    "$(grep -m1 -E '_rkmpp' "$log" || true)"
}

echo "== ffmpeg decode: hardware =="
run_decode h264_1080p_hw h264_rkmpp h264_1080p.mp4
run_decode hevc_1080p_hw hevc_rkmpp hevc_1080p.mp4
run_decode hevc_4k_hw hevc_rkmpp hevc_4k.mp4
run_decode hevc_10bit_hw hevc_rkmpp hevc_10bit_1080p.mp4
echo "== ffmpeg decode: -hwaccel rkmpp =="
run_hwaccel h264_1080p h264_1080p.mp4
run_hwaccel hevc_1080p hevc_1080p.mp4
run_hwaccel hevc_4k hevc_4k.mp4
echo "== ffmpeg decode: software baseline =="
run_decode h264_1080p_sw h264 h264_1080p.mp4
run_decode hevc_1080p_sw hevc hevc_1080p.mp4
run_decode hevc_4k_sw hevc hevc_4k.mp4
echo

run_mpv() {
  local name=$1 file=$2
  local log=$LOGS/mpv_${name}.log
  LD_LIBRARY_PATH="$PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
    timeout 40 "$MPV" --no-config --vo=gpu --profile=fast --hwdec=rkmpp-copy --volume=15 --length=6 \
    --terminal=yes --msg-level=all=info "$MEDIA/$file" >"$log" 2>&1
  local rc=$?
  printf 'MPV %-26s rc=%s hwdec=%s dropped=%s\n' "$name" "$rc" \
    "$(grep -ci 'using hardware decoding (rkmpp-copy)' "$log" || true)" \
    "$(grep -o 'Dropped: [0-9]*' "$log" | tail -1 || true)"
}

echo "== mpv direct zero-copy attempt =="
LD_LIBRARY_PATH="$PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"   timeout 20 "$MPV" --no-config --vo=gpu --hwdec=rkmpp --length=2 --no-audio   --msg-level=all=v "$MEDIA/h264_1080p.mp4" >"$LOGS/mpv_direct_rkmpp.log" 2>&1
echo "MPV direct rc=$? could_not_create=$(grep -c 'Could not create device' "$LOGS/mpv_direct_rkmpp.log" || true)"
echo "== mpv hardware playback (rkmpp-copy) =="
run_mpv h264_1080p h264_1080p.mp4
run_mpv hevc_1080p hevc_1080p.mp4
run_mpv hevc_4k hevc_4k.mp4
echo "== mpv seek =="
LD_LIBRARY_PATH="$PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
  timeout 40 "$MPV" --no-config --vo=gpu --profile=fast --hwdec=rkmpp-copy --volume=15 --start=2 --length=3 \
  --terminal=yes --msg-level=all=info "$MEDIA/h264_1080p.mp4" >"$LOGS/mpv_seek.log" 2>&1
echo "MPV seek rc=$? hwdec=$(grep -ci 'using hardware decoding (rkmpp-copy)' "$LOGS/mpv_seek.log" || true)"
echo

echo "== mpv window evidence =="
LD_LIBRARY_PATH="$PREFIX/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
  "$MPV" --no-config --vo=gpu --profile=fast --hwdec=rkmpp-copy --volume=15 --length=10 --terminal=yes \
  --msg-level=all=info "$MEDIA/h264_1080p.mp4" >"$LOGS/mpv_window.log" 2>&1 &
mpv_pid=$!
sleep 3
hyprctl clients -j >"$LOGS/hypr-clients-during-mpv.json" 2>/dev/null || true
if command -v grim >/dev/null 2>&1; then
  geom=$(jq -r '.[] | select((.class // "") | test("mpv"; "i")) | "\(.at[0]),\(.at[1]) \(.size[0])x\(.size[1])"' \
    "$LOGS/hypr-clients-during-mpv.json" 2>/dev/null | head -1)
  if [[ -n $geom ]]; then
    grim -g "$geom" "$LOGS/mpv-window.png" 2>"$LOGS/grim.err" && echo "screenshot=$LOGS/mpv-window.png ($geom)"
  else
    echo "screenshot skipped: mpv geometry not found"
  fi
fi
wait "$mpv_pid"
python3 - "$LOGS/hypr-clients-during-mpv.json" <<'PY'
import json,sys
try:
    data=json.load(open(sys.argv[1]))
    rows=[{'class':x.get('class'),'title':x.get('title'),'mapped':x.get('mapped')}
          for x in data if 'mpv' in (x.get('class') or '').lower()]
    print('MPV_WINDOWS',json.dumps(rows,ensure_ascii=False))
except Exception as exc:
    print('MPV_WINDOWS_ERROR',exc)
PY
echo

echo "== release after playback =="
sleep 2
if command -v fuser >/dev/null 2>&1; then
  fuser -v /dev/mpp_service 2>&1 || echo "no mpp_service holders"
fi
pgrep -a ffmpeg || echo "no ffmpeg processes"
pgrep -a mpv || echo "no mpv processes"
echo
echo "== media sizes =="
ls -lh "$MEDIA"
echo "VERIFY_SCRIPT_DONE"