"""Configure only the independent, task-owned graphical image root."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import uuid

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / 'artifacts/2026-12-10-omarchy-live'
WORK = Path('/var/tmp/recomputer-omarchy-live-20261210')
ROOT = WORK / 'rootfs'
assert os.name == 'posix' and ROOT.resolve() == ROOT
assert (WORK / 'task-id').read_text().strip() == 'recomputer-omarchy-live-20261210'
evidence = json.loads((OUT / 'native-validation.json').read_text())
assert evidence['arch_mesa_hardware_renderer'] and evidence['nested_hyprland_quickshell_foot']
assert not any(ROOT.joinpath('home').iterdir())


def write(relative, content, mode=0o644):
    path = ROOT / relative
    assert path.parent.resolve().is_relative_to(ROOT)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        path.unlink()
    path.write_bytes(content.encode())
    path.chmod(mode)


def systemctl(*args):
    subprocess.run(['systemctl', '--root', str(ROOT), *args], check=True, capture_output=True)


plan = json.loads((BASE / 'artifacts/2026-12-09-omarchy-integrated/layout.json').read_text())
plan.update(image_name='rk3576-omarchy-desktop-20261210.img', image_bytes=12 * 1024**3)
plan['root_sectors'] = plan['image_bytes'] // 512 - 2048 - plan['root_start']
plan.update({key: str(uuid.uuid4()) for key in ['disk_guid', 'boot_guid', 'root_guid', 'boot_uuid', 'root_uuid']})
(OUT / 'layout.json').write_text(json.dumps(plan, indent=2))
# Retain the exact working board DTB. No supply patch is applied.
dtb = ROOT / 'boot/dtb/rockchip/rk3576-recomputer-rk3576-devkit.dtb'
assert hashlib.file_digest(dtb.open('rb'), 'sha256').hexdigest() == '824c586f940d2f323651979464881354b5e9d5d41b29d91e315df238a21852f0'
env = f'''verbosity=4
bootlogo=false
console=both
rootdev=UUID={plan['root_uuid']}
rootfstype=ext4
fdtfile=rockchip/rk3576-recomputer-rk3576-devkit.dtb
eeprom_dtb_select=off
docker_optimizations=off
extraargs=rw pcie_aspm=off plymouth.enable=0 firmware_class.path=/usr/lib/firmware/vendor-rk3576
'''
write('boot/armbianEnv.txt', env)
write('boot/armbianEnv.txt.dist', env)
write('etc/fstab', f"UUID={plan['root_uuid']} / ext4 defaults,noatime 0 1\nUUID={plan['boot_uuid']} /boot ext4 defaults,noatime 0 2\n")
(ROOT / 'etc/modprobe.d/99-rk3576-bringup-safe.conf').unlink()
# Load Panfrost in early userspace, before disable-unused can drop its supply.
# This changes the new image only; current Armbian boot remains untouched.
mkinitcpio = '''MODULES=(panfrost mmc_block ext4)
BINARIES=()
FILES=()
HOOKS=(base udev modconf block filesystems keyboard fsck)
COMPRESSION='gzip'
COMPRESSION_OPTIONS=(-1)
'''
write('etc/mkinitcpio-rk3576.conf', mkinitcpio)
write('etc/mkinitcpio.conf.d/zz-recomputer-rk3576.conf', mkinitcpio)
write('etc/modules-load.d/recomputer-gpu.conf', 'panfrost\n')
systemctl('unmask', 'greetd.service')
systemctl('enable', 'greetd.service')
systemctl('set-default', 'graphical.target')
unit = (ROOT / 'etc/systemd/system/recomputer-firstboot.service').read_text()
unit = unit.replace('Before=sshd.service getty@tty1.service', 'Before=sshd.service getty@tty1.service greetd.service')
write('etc/systemd/system/recomputer-firstboot.service', unit)
write('etc/systemd/system/greetd.service.d/20-owner-required.conf', '''[Unit]
After=recomputer-firstboot.service
Requires=recomputer-firstboot.service
ConditionPathExists=/var/lib/recomputer-firstboot/owner-created
''')
first = (ROOT / 'usr/local/sbin/recomputer-firstboot').read_text()
first = first.replace('Log in on the console. GPU testing is still required before recomputer-start-omarchy.',
                      'Starting the Omarchy login screen. Use your new account to log in.')
write('usr/local/sbin/recomputer-firstboot', first, 0o755)
monitors = (ROOT / 'etc/skel/.config/hypr/monitors.lua').read_text()
monitors += '\n-- RK3576 default: a practical first desktop on a 4K-capable HDMI display.\nhl.monitor({ output = "HDMI-A-1", mode = "1920x1080@60", position = "auto", scale = 1 })\nhl.env("GDK_SCALE", "1")\n'
write('etc/skel/.config/hypr/monitors.lua', monitors)
profile = {
    'profile': 'rk3576-omarchy-desktop-20261210', 'version': '4.6.0',
    'kernel': plan['kernel_release'], 'boot': 'U-Boot + ext4; original matched vendor BSP',
    'network': 'NetworkManager + systemd-resolved', 'full_app_catalog': False,
    'native_gpu_rendering_tested': True, 'native_nested_desktop_tested': True,
    'fresh_image_boot_tested': False, 'direct_drm_desktop_tested': False,
    'original_dtb_unchanged': True, 'panfrost_early_initramfs': True,
    'graphical_login': 'greetd after first-owner console setup',
    'generic_upgrade_reset_boot_switch': False,
}
write('etc/recomputer-omarchy.json', json.dumps(profile, indent=2) + '\n')
subprocess.run(['python3', str(BASE / 'tools/omarchy/apply_firstboot_recovery.py'), '--root', str(ROOT), '--seed-clock'], check=True)
subprocess.run(['python3', str(BASE / 'tools/omarchy/apply_board_runtime_fixes.py'), '--root', str(ROOT)], check=True)
subprocess.run(['python3', str(BASE / 'tools/omarchy/apply_bluetooth_uart.py'), '--root', str(ROOT)], check=True)
subprocess.run(['python3', str(BASE / 'tools/omarchy/configure_gpt_relocation.py')], check=True)
subprocess.run(['systemd-analyze', '--man=no', '--root=' + str(ROOT), 'verify',
                'greetd.service', 'recomputer-firstboot.service', 'sshd.service'],
               check=True, stdout=(OUT / 'logs/graphical-unit-verification.txt').open('w'), stderr=subprocess.STDOUT)
(WORK / 'configured-live').touch()
print('GRAPHICAL_PROFILE_CONFIGURED_ORIGINAL_DTB_PRESERVED')
