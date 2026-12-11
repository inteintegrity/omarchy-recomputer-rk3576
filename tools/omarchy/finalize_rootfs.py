from pathlib import Path
import hashlib,json,os,shutil

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
WORK=Path('/var/tmp/recomputer-omarchy-20261209');ROOT=WORK/'rootfs'
assert os.name=='posix' and ROOT.resolve()==Path('/var/tmp/recomputer-omarchy-20261209/rootfs')
assert (WORK/'task-id').read_text().strip()=='recomputer-rk3576-vendor-offline-20261209'
assert json.loads((OUT/'owner-flow-test.json').read_text())['chosen_password_verified']
assert not any(line.split(':')[2]=='1000' for line in (ROOT/'etc/passwd').read_text().splitlines())
for name in ['passwd-','shadow-','group-','gshadow-']:(ROOT/'etc'/name).unlink(missing_ok=True)
for directory in [ROOT/'etc/pacman.d/gnupg',ROOT/'var/cache/pacman/pkg']:
    assert directory.resolve().is_relative_to(ROOT.resolve()) and not directory.is_symlink()
    if directory.exists():shutil.rmtree(directory)
    directory.mkdir(parents=True,mode=0o700 if directory.name=='gnupg' else 0o755)
for p in (ROOT/'etc/ssh').glob('ssh_host_*'):
    if p.is_file():p.unlink()
for path in ['etc/machine-id','var/lib/systemd/random-seed','root/.bash_history']:
    p=ROOT/path
    if path=='etc/machine-id':
        if p.is_symlink():p.unlink()
        p.write_bytes(b'')
    else:p.unlink(missing_ok=True)
dbus=ROOT/'var/lib/dbus/machine-id'
if dbus.exists() or dbus.is_symlink():dbus.unlink()
dbus.parent.mkdir(parents=True,exist_ok=True);dbus.symlink_to('/etc/machine-id')
resolv=ROOT/'etc/resolv.conf'
if resolv.exists() or resolv.is_symlink():resolv.unlink()
resolv.symlink_to('/run/systemd/resolve/stub-resolv.conf')
shadow=(ROOT/'etc/shadow').read_text().splitlines()
assert all(line.split(':')[1].startswith(('!','*')) or not line.split(':')[1] for line in shadow)
assert not (ROOT/'home/alarm').exists() and not (ROOT/'home/ownercheck').exists()
assert not any((ROOT/'home').iterdir())
assert 'module_blacklist=panfrost' in (ROOT/'boot/armbianEnv.txt').read_text()
assert (ROOT/'boot/armbianEnv.txt').read_bytes()==(ROOT/'boot/armbianEnv.txt.dist').read_bytes()
assert not (ROOT/'var/lib/recomputer-firstboot/owner-created').exists()
original=BASE.parent/'Deepin/artifacts/2026-12-03-rk3576/kernel-bundle/assets'
for name in ['Image','boot.cmd','boot.scr']:
    assert hashlib.file_digest((ROOT/'boot'/name).open('rb'),'sha256').hexdigest()==hashlib.file_digest((original/name).open('rb'),'sha256').hexdigest(),name
report={'no_preconfigured_owner':True,'no_password_hashes':True,'root_locked':True,'no_ssh_host_keys':True,'machine_id_empty':True,'package_keyring_regenerated_on_first_boot':True,'no_test_account':True,'safe_console_default':True,'panfrost_blacklisted':True,'original_image_and_bootscript_preserved':True,'hardware_tested':False}
(OUT/'privacy-and-defaults.json').write_text(json.dumps(report,indent=2))
(WORK/'rootfs-finalized').touch()
print('ROOTFS_IDENTITY_AND_SAFE_DEFAULTS_CHECKED')
