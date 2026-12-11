"""Install the board-verified Rockchip video stack into a clean rootfs."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,tarfile
p=argparse.ArgumentParser()
p.add_argument('--root',required=True)
p.add_argument('--archive',required=True)
p.add_argument('--sha256')
a=p.parse_args()
root=Path(a.root).resolve()
assert os.name=='posix' and os.geteuid()==0
assert root==Path('/') or root==Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
profile_path=root/'etc/recomputer-omarchy.json';profile=json.loads(profile_path.read_text())
assert profile['profile']=='rk3576-omarchy-desktop-20261210'
archive=Path(a.archive).resolve()
assert archive.is_file() and not archive.is_symlink()
if a.sha256:
    assert hashlib.file_digest(archive.open('rb'),'sha256').hexdigest()==a.sha256
dest=root/'opt/recomputer-video'
assert not dest.is_symlink()
if dest.exists():
    shutil.rmtree(dest)
dest.mkdir(parents=True)
with tarfile.open(archive,'r:gz') as tar:
    for member in tar.getmembers():
        parts=Path(member.name).parts
        assert not member.name.startswith('/') and '..' not in parts,member.name
    tar.extractall(dest)
assert (dest/'bin/ffmpeg').is_file(),'ffmpeg missing from archive'
assert (dest/'bin/ffprobe').is_file(),'ffprobe missing from archive'
assert list(dest.glob('lib/libavcodec.so.63')),'libavcodec.so.63 missing'
assert list(dest.glob('lib/librockchip_mpp.so*')),'MPP library missing'
assert list(dest.glob('lib/librga.so*')),'RGA library missing'
(dest/'README.txt').write_text('''RK3576 hardware video stack
Built on the board from ffmpeg-rockchip, nyanmisaka/mpp and nyanmisaka/rk-mirrors.
Use the wrappers in /usr/local/bin: ffmpeg-rk, ffprobe-rk, mpv-rk.
System libav*/libdrm/Mesa are not replaced; only these wrappers set
LD_LIBRARY_PATH to this prefix. Decoding needs membership in the video group.
''')
bindir=root/'usr/local/bin';bindir.mkdir(parents=True,exist_ok=True)
libraries='/opt/recomputer-video/lib'
wrappers={
 'ffmpeg-rk':f'#!/bin/sh\nexport LD_LIBRARY_PATH={libraries}${{LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}}\nexec /opt/recomputer-video/bin/ffmpeg "$@"\n',
 'ffprobe-rk':f'#!/bin/sh\nexport LD_LIBRARY_PATH={libraries}${{LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}}\nexec /opt/recomputer-video/bin/ffprobe "$@"\n',
 'mpv-rk':f'#!/bin/sh\nexport LD_LIBRARY_PATH={libraries}${{LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}}\nexec /usr/bin/mpv --profile=fast --vo=gpu --hwdec=rkmpp-copy "$@"\n',
}
for name,text in wrappers.items():
    target=bindir/name
    assert not target.is_symlink()
    target.write_text(text)
    target.chmod(0o755)
applications=root/'usr/share/applications';applications.mkdir(parents=True,exist_ok=True)
entry=applications/'mpv-rk.desktop'
assert not entry.is_symlink()
entry.write_text('''[Desktop Entry]
Type=Application
Name=MPV (Rockchip hard decode)
Comment=Play videos through the Rockchip MPP decoder
Exec=mpv-rk %F
Icon=mpv
Terminal=false
Categories=AudioVideo;Player;
MimeType=video/mp4;video/x-matroska;video/webm;video/mpeg;video/quicktime;
''')
entry.chmod(0o644)
profile['video_hwaccel']={
 'prefix':'/opt/recomputer-video',
 'build_sources':{'ffmpeg':'nyanmisaka/ffmpeg-rockchip 9f4b3ed',
                  'mpp':'nyanmisaka/mpp 848b885','rga':'nyanmisaka/rk-mirrors 1d330cc'},
 'decoders':['h264_rkmpp','hevc_rkmpp','mjpeg_rkmpp'],
 'filters':['scale_rkrga','vpp_rkrga','overlay_rkrga'],
 'wrappers':list(wrappers),
 'system_libraries_replaced':False,
 'verified_report':'artifacts/2026-12-10-video-hwaccel/verification.json'}
profile_path.write_text(json.dumps(profile,indent=2)+'\n')
if root==Path('/') and shutil.which('update-desktop-database'):
    subprocess.run(['update-desktop-database','/usr/share/applications'],check=False)
print('VIDEO_HWACCEL_INSTALLED',str(root),str(dest))