"""Expose verified vendor firmware paths and bounded multimedia permissions."""
from pathlib import Path
import argparse,json,os,subprocess
p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args()
root=Path(a.root).resolve()
assert os.name=='posix' and os.geteuid()==0
assert root==Path('/') or root==Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
profile_path=root/'etc/recomputer-omarchy.json';profile=json.loads(profile_path.read_text())
assert profile['profile']=='rk3576-omarchy-desktop-20261210'
firmware=root/'usr/lib/firmware'
aliases=['aic8800_fw','regulatory.db','regulatory.db.p7s']
for name in aliases:
 source=firmware/'vendor-rk3576'/name
 assert source.exists(),str(source)
 dest=firmware/name;target=Path('vendor-rk3576')/name
 if dest.is_symlink():assert dest.readlink()==target,str(dest)
 else:
  assert not dest.exists(),'Refusing to replace existing firmware: '+str(dest)
  dest.symlink_to(target,target_is_directory=source.is_dir())
rules=root/'etc/udev/rules.d/70-recomputer-multimedia.rules';rules.parent.mkdir(parents=True,exist_ok=True)
rules.write_text('''# RK3576 accelerator access for local video-group users.
KERNEL=="mpp_service", GROUP="video", MODE="0660"
KERNEL=="rga", GROUP="video", MODE="0660"
SUBSYSTEM=="dma_heap", GROUP="video", MODE="0660"
''')
# Keep the regulatory database available when cfg80211 initializes early.
for relative in ['etc/mkinitcpio-rk3576.conf','etc/mkinitcpio.conf.d/zz-recomputer-rk3576.conf']:
 config=root/relative
 text=config.read_text()
 files='FILES=(/usr/lib/firmware/vendor-rk3576/regulatory.db /usr/lib/firmware/vendor-rk3576/regulatory.db.p7s)'
 text=text.replace('FILES=()',files)
 config.write_text(text)
profile['vendor_firmware_aliases']=aliases
profile['multimedia_device_group']='video'
profile_path.write_text(json.dumps(profile,indent=2)+'\n')
if root==Path('/'):
 gid=int(next(line.split(':')[2] for line in Path('/etc/group').read_text().splitlines() if line.startswith('video:')))
 for name in ['/dev/mpp_service','/dev/rga','/dev/dma_heap/system','/dev/dma_heap/system-uncached','/dev/dma_heap/reserved']:
  dest=Path(name)
  if dest.exists():os.chown(dest,0,gid);os.chmod(dest,0o660)
 subprocess.run(['udevadm','control','--reload-rules'],check=True)
print('BOARD_FIRMWARE_ALIASES_AND_VIDEO_PERMISSIONS_APPLIED',str(root))

