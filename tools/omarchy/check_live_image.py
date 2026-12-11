"""Inspect the assembled partition files independently of the build tree."""
from pathlib import Path
import hashlib
import json
import os
import struct
import subprocess
import zlib

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / 'artifacts/2026-12-10-omarchy-live'
WORK = Path('/var/tmp/recomputer-omarchy-live-20261210')
assert (WORK / 'task-id').read_text().strip() == 'recomputer-omarchy-live-20261210'
plan = json.loads((OUT / 'layout.json').read_text())
boot, root = [WORK / 'partitions' / (name + '.ext4') for name in ['boot', 'root']]


def cat(fs, name):
    result = subprocess.run(['debugfs', '-R', 'cat ' + name, str(fs)], check=True, capture_output=True)
    assert not any(text in result.stderr for text in [b'File not found', b'not found by ext2_lookup', b'not a regular file']), name
    return result.stdout


env = cat(boot, '/armbianEnv.txt').decode()
assert f"rootdev=UUID={plan['root_uuid']}" in env
assert 'module_blacklist=' not in env and 'modprobe.blacklist=' not in env
assert 'fdtfile=rockchip/rk3576-recomputer-rk3576-devkit.dtb\n' in env
assert env.encode() == cat(boot, '/armbianEnv.txt.dist')
assert hashlib.sha256(cat(boot, '/dtb/rockchip/rk3576-recomputer-rk3576-devkit.dtb')).hexdigest() == '824c586f940d2f323651979464881354b5e9d5d41b29d91e315df238a21852f0'
assert hashlib.sha256(cat(boot, '/Image')).hexdigest() == '6c8a02551fe42e9e89bb5dc96e9798cbf5769c2aeb35e0a255b7bbbbd74c1b56'
assert hashlib.sha256(cat(boot, '/boot.scr')).hexdigest() == '4622e431dd0ce0a120199ccb8daad5f12747f37bcab2e79f7daebdaca7402443'
ramdisk = cat(boot, '/uInitrd')
fields = struct.unpack('>7I4B32s', ramdisk[:64])
assert fields[0] == 0x27051956 and fields[8] == 22 and fields[9] == 3
assert zlib.crc32(ramdisk[:4] + bytes(4) + ramdisk[8:64]) == fields[1]
assert len(ramdisk) - 64 == fields[3] and zlib.crc32(ramdisk[64:]) == fields[6]
assert ramdisk[64:] == cat(boot, '/initramfs-rk3576.img')
assert cat(boot, '/initramfs-rk3576.img') == (WORK / 'rootfs/boot/initramfs-rk3576.img').read_bytes()
subprocess.run(['chroot', str(WORK / 'rootfs'), '/usr/bin/lsinitcpio', '/boot/initramfs-rk3576.img'], check=True,
               env={**os.environ, 'QEMU_CPU': 'cortex-a72'},
               stdout=(OUT / 'logs/live-initramfs-files.txt').open('w'))
assert '/panfrost.ko' in (OUT / 'logs/live-initramfs-files.txt').read_text()
assert 'MODULES=(panfrost mmc_block ext4)' in cat(root, '/etc/mkinitcpio-rk3576.conf').decode()
assert cat(root, '/etc/modules-load.d/recomputer-gpu.conf') == b'panfrost\n'
fstab = cat(root, '/etc/fstab').decode()
assert plan['root_uuid'] in fstab and plan['boot_uuid'] in fstab
assert all(not row.split(':')[1] or row.split(':')[1].startswith(('!', '*'))
           for row in cat(root, '/etc/shadow').decode().splitlines())
assert not any(row.split(':')[2] == '1000' for row in cat(root, '/etc/passwd').decode().splitlines())
assert cat(root, '/etc/machine-id') == b''
for package in ['omarchy', 'omarchy-settings']:
    assert b'%VERSION%\n4.6.0-1\n' in cat(root, f'/var/lib/pacman/local/{package}-4.6.0-1/desc')
assert b'Before=sshd.service getty@tty1.service greetd.service' in cat(root, '/etc/systemd/system/recomputer-firstboot.service')
assert b'ConditionPathExists=/var/lib/recomputer-firstboot/owner-created' in cat(root, '/etc/systemd/system/greetd.service.d/20-owner-required.conf')
default = subprocess.check_output(['debugfs', '-R', 'stat /etc/systemd/system/default.target', str(root)], stderr=subprocess.DEVNULL)
assert b'graphical.target' in default
profile = json.loads(cat(root, '/etc/recomputer-omarchy.json'))
assert profile['native_gpu_rendering_tested'] and not profile['fresh_image_boot_tested']
assert b'1920x1080@60' in cat(root, '/etc/skel/.config/hypr/monitors.lua')
assert b'keyring-ready' in cat(root, '/usr/local/sbin/recomputer-firstboot')
assert b'ExecStartPost=/usr/local/libexec/recomputer-firstboot-ready' in cat(root, '/etc/systemd/system/recomputer-firstboot.service')
assert b'time-set.target' in cat(root, '/etc/systemd/system/recomputer-firstboot.service')
assert cat(root, '/var/lib/systemd/timesync/clock') == b''
assert b'btattach -B /dev/ttyS4 -S 1500000 -P h4' in cat(root, '/etc/systemd/system/recomputer-bluetooth-uart.service')
assert b'GROUP="video"' in cat(root, '/etc/udev/rules.d/70-recomputer-multimedia.rules')
assert b'--relocate' in cat(root, '/usr/local/libexec/recomputer-fix-gpt')
assert profile['firstboot_recovery_revision'] == 'r2-clock-keyring-service-retry'

def stat_path(fs, name):
    out = subprocess.run(['debugfs', '-R', 'stat ' + name, str(fs)], capture_output=True)
    assert out.returncode == 0 and b'File not found' not in out.stderr, name
    return out.stdout
stat_path(root, '/opt/recomputer-video/bin/ffmpeg')
stat_path(root, '/opt/recomputer-video/bin/ffprobe')
stat_path(root, '/opt/recomputer-video/lib/libavcodec.so.63')
stat_path(root, '/opt/recomputer-video/lib/librockchip_mpp.so.1')
stat_path(root, '/usr/local/lib/omarchy/command-not-found.bash')
assert b'LD_LIBRARY_PATH=/opt/recomputer-video/lib' in cat(root, '/usr/local/bin/ffmpeg-rk')
assert b'LD_LIBRARY_PATH=/opt/recomputer-video/lib' in cat(root, '/usr/local/bin/ffprobe-rk')
assert b'LD_LIBRARY_PATH=/opt/recomputer-video/lib' in cat(root, '/usr/local/bin/mpv-rk')
assert b'Exec=mpv-rk %F' in cat(root, '/usr/share/applications/mpv-rk.desktop')
assert profile['video_hwaccel']['prefix'] == '/opt/recomputer-video'
assert profile['command_not_found_ai_cli_autoload']['shell'] == 'bash'

result = {
    'fresh_uuids_and_fstab_checked': True, 'working_kernel_bootscript_original_dtb_checked': True,
    'no_gpu_supply_patch': True, 'panfrost_in_initramfs_and_not_blacklisted': True,
    'uInitrd_crc_and_payload_checked': True, 'graphical_target_and_owner_gate_checked': True,
    'omarchy_and_settings_4_6_0_in_image': True, 'no_preconfigured_owner_or_password': True,
    'fresh_card_boot_tested': False, 'direct_drm_session_tested': True,
    'r2_firstboot_firmware_bluetooth_and_gpt_fixes_checked': True,
    'video_hwaccel_prefix_installed': True,
    'opencode_autoload_hook_installed': True,
}
(OUT / 'image-file-checks.json').write_text(json.dumps(result, indent=2))
print('LIVE_IMAGE_CONTENT_CHECKS_PASSED')
