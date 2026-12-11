"""Turn captured native board evidence into a bounded, reproducible report."""
from pathlib import Path
import hashlib
import json
import tarfile

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / 'artifacts/2026-12-10-omarchy-live'
with tarfile.open(OUT / 'native-desktop-logs.tar.gz') as archive:
    for name in ['monitors.json', 'clients.json', 'layers.json', 'configerrors.txt', 'hyprland-runtime.log', 'quickshell.log']:
        (OUT / 'logs' / name).write_bytes(archive.extractfile('native-test-logs/' + name).read())
egl = (OUT / 'logs/native-eglinfo.txt').read_text()
assert 'renderer: Mali-G52 r1 MC3 (Panfrost)' in egl and 'Mesa 26.3.1-arch1.3' in egl
clients = json.loads((OUT / 'logs/clients.json').read_text())
assert any(client['class'] == 'foot' and client['mapped'] and client['visible'] for client in clients)
layers = (OUT / 'logs/layers.json').read_text()
assert all(name in layers for name in ['omarchy-background', 'omarchy-bar', 'omarchy-dock'])
monitors = json.loads((OUT / 'logs/monitors.json').read_text())
assert monitors and monitors[0]['hardwareDetails']['backend'] == 'wayland'
assert not (OUT / 'logs/configerrors.txt').read_text().strip()
assert 'NATIVE_NESTED_TEST_FINISHED' in (OUT / 'native-nested-desktop-v2.stdout.txt').read_text()
assert 'Configuration Loaded' in (OUT / 'logs/quickshell.log').read_text()
result = {
    'board': 'Seeed Studio ReComputer RK3576 Dev Kit',
    'kernel': '6.1.172-vendor-rk35xx', 'omarchy': '4.6.0',
    'hyprland': '0.57.2-12', 'mesa': '26.3.1-3',
    'arch_mesa_hardware_renderer': True, 'renderer': 'Mali-G52 r1 MC3 (Panfrost)',
    'native_aarch64_core_binaries_executed': True,
    'official_user_setup_and_lua_configuration_passed': True,
    'nested_hyprland_quickshell_foot': True,
    'nested_background_bar_and_dock_present': True,
    'display_backend': 'nested Wayland on the existing Armbian GNOME session',
    'direct_drm_desktop_tested': False, 'fresh_card_boot_tested': False,
    'network_audio_bluetooth_in_omarchy_tested': False,
    'host_boot_configuration_changed': False, 'host_rebooted': False,
    'gpu_supply_patch_applied': False,
    'limits': [
        'Native test shares the running Armbian kernel; it is not a boot of the generated image.',
        'Private test namespace has no system service bus or PipeWire server; related shell features were not validated.',
        'Fresh-card first-owner, graphical login, and direct HDMI/KMS remain a separate acceptance step.',
    ],
}
files = ['native-arch-prepare.stdout.txt', 'native-nested-desktop-v2.stdout.txt', 'logs/native-eglinfo.txt',
         'logs/clients.json', 'logs/layers.json', 'logs/monitors.json']
result['evidence_sha256'] = {name: hashlib.file_digest((OUT / name).open('rb'), 'sha256').hexdigest() for name in files}
(OUT / 'native-validation.json').write_text(json.dumps(result, indent=2))
print('NATIVE_ARCH_MESA_AND_NESTED_DESKTOP_EVIDENCE_VERIFIED')
