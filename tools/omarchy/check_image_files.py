from pathlib import Path
import hashlib,json,struct,subprocess,zlib,argparse

BASE=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--integrated',action='store_true');args=parser.parse_args()
BSP_OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
OUT=BASE/('artifacts/2026-12-09-omarchy-integrated' if args.integrated else 'artifacts/2026-12-09-omarchy-prototype')
WORK=Path('/var/tmp/recomputer-omarchy-integrated-20261209' if args.integrated else '/var/tmp/recomputer-omarchy-20261209')
assert (WORK/'rootfs-finalized').is_file()
plan=json.loads((OUT/'layout.json').read_text())
boot=WORK/'partitions/boot.ext4';root=WORK/'partitions/root.ext4'
def cat(fs,path):
    r=subprocess.run(['debugfs','-R','cat '+path,str(fs)],check=True,capture_output=True)
    return r.stdout
env=cat(boot,'/armbianEnv.txt').decode()
assert f"rootdev=UUID={plan['root_uuid']}" in env
assert 'module_blacklist=panfrost' in env and 'eeprom_dtb_select=off' in env
assert 'fdtfile=rockchip/rk3576-recomputer-rk3576-devkit.dtb\n' in env
assert env.encode()==cat(boot,'/armbianEnv.txt.dist')
fstab=cat(root,'/etc/fstab').decode()
assert plan['root_uuid'] in fstab and plan['boot_uuid'] in fstab
assert b'rk3576-vendor-offline-20261209' in cat(root,'/etc/recomputer-prototype.json')
assert b'blacklist panfrost' in cat(root,'/etc/modprobe.d/99-rk3576-bringup-safe.conf')
shadow=cat(root,'/etc/shadow').decode().splitlines()
assert all(not line.split(':')[1] or line.split(':')[1].startswith(('!','*')) for line in shadow)
assert all(line.split(':')[2]!='1000' for line in cat(root,'/etc/passwd').decode().splitlines())
assert b'ConditionPathExists=/var/lib/recomputer-firstboot/owner-created' in cat(root,'/etc/systemd/system/sshd.service.d/10-owner-required.conf')
assets=BASE.parent/'Deepin/artifacts/2026-12-03-rk3576/kernel-bundle/assets'
for name in ['Image','boot.cmd','boot.scr']:
    assert hashlib.sha256(cat(boot,'/'+name)).hexdigest()==hashlib.file_digest((assets/name).open('rb'),'sha256').hexdigest()
for name,source in [('rk3576-recomputer-rk3576-devkit.dtb',BSP_OUT/'bsp/dtb/original/rk3576-recomputer-rk3576-devkit.dtb'),('rk3576-recomputer-rk3576-devkit-gpu-supply-candidate.dtb',BSP_OUT/'bsp/dtb/candidate/rk3576-recomputer-rk3576-devkit.dtb')]:
    assert hashlib.sha256(cat(boot,'/dtb/rockchip/'+name)).hexdigest()==hashlib.file_digest(source.open('rb'),'sha256').hexdigest()
ramdisk=cat(boot,'/uInitrd')
fields=struct.unpack('>7I4B32s',ramdisk[:64])
assert fields[0]==0x27051956 and fields[8]==22 and fields[9]==3
assert zlib.crc32(ramdisk[:4]+bytes(4)+ramdisk[8:64])==fields[1]
assert len(ramdisk)-64==fields[3] and zlib.crc32(ramdisk[64:])==fields[6]
result={'boot_env_root_uuid_verified':True,'fstab_uuids_verified':True,'safe_dtb_default':True,'candidate_dtb_separate':True,'panfrost_blacklist_in_image':True,'image_and_bootscript_match_archived_bsp':True,'uInitrd_crc_and_architecture_verified':True,'no_preconfigured_owner_or_password_in_filesystem':True,'owner_required_for_sshd':True,'hardware_boot_tested':False}
if args.integrated:
    assert b'recomputer-omarchy-user-setup' in cat(root,'/usr/local/sbin/recomputer-firstboot')
    assert b'NetworkManager' in cat(root,'/etc/recomputer-omarchy.json')
    # v4.6.0 upstream still ships a legacy 4.0.0.alpha fallback file. The
    # package database is the release authority; also compare fallback bytes.
    for package in ['omarchy','omarchy-settings']:
        assert b'%VERSION%\n4.6.0-1\n' in cat(root,f'/var/lib/pacman/local/{package}-4.6.0-1/desc')
    assert cat(root,'/usr/share/omarchy/version')==(WORK/'source/version').read_bytes()
    assert b'require("default.hypr.omarchy")' in cat(root,'/etc/skel/.config/hypr/hyprland.lua')
    assert b'HOOKS=(base udev modconf block filesystems keyboard fsck)' in cat(root,'/etc/mkinitcpio.conf.d/zz-recomputer-rk3576.conf')
    result.update(omarchy_core_payload_in_image=True,omarchy_owner_setup_hook_in_image=True,board_initramfs_override_in_image=True)
(OUT/'image-file-checks.json').write_text(json.dumps(result,indent=2))
print('ASSEMBLED_FILESYSTEM_CONTENT_CHECKS_PASSED')
