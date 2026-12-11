from pathlib import Path
import os,shutil,hashlib,json,subprocess,uuid
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-integrated'
WORK=Path('/var/tmp/recomputer-omarchy-integrated-20261209');ROOT=WORK/'rootfs'
assert os.name=='posix' and ROOT.resolve()==Path('/var/tmp/recomputer-omarchy-integrated-20261209/rootfs')
assert (WORK/'task-id').read_text().strip()=='recomputer-omarchy-integrated-20261209'
owner=json.loads((OUT/'owner-flow-test.json').read_text())
assert owner['hyprland_lua_configuration_validated'] and owner['omarchy_official_user_finalizer_executed']
assert 'config ok' in (OUT/'logs/hyprland-config-check.txt').read_text()
assert not (ROOT/'home/ownercheck').exists() and not any((ROOT/'home').iterdir())
assert '0 altered files' in (OUT/'bsp-package-integrity.txt').read_text()
assert 'Errors occurred, no packages were upgraded.' in (OUT/'logs/prototype-upgrade-denied.txt').read_text()
assert 'Applying Omarchy etc-overrides...' in (OUT/'settings-post-install-recovery.log').read_text()
def same(a,b):return hashlib.file_digest(a.open('rb'),'sha256').hexdigest()==hashlib.file_digest(b.open('rb'),'sha256').hexdigest()
for name in ['omarchy-provision-user','omarchy-provision-first-run','omarchy-hw-platform','omarchy-lifecycle-dispatch','omarchy-shell']:
 assert same(ROOT/'usr/bin'/name,WORK/'source/bin'/name),name
assert same(ROOT/'etc/skel/.config/hypr/hyprland.lua',WORK/'source/config/hypr/hyprland.lua')
# Retain source migration defaults; erase all build/test identity.
for name in ['passwd-','shadow-','group-','gshadow-']:(ROOT/'etc'/name).unlink(missing_ok=True)
for relative in ['etc/pacman.d/gnupg','var/cache/pacman/pkg','var/lib/recomputer-firstboot']:
 directory=ROOT/relative
 assert not directory.is_symlink() and directory.resolve().is_relative_to(ROOT)
 if directory.exists():shutil.rmtree(directory)
 directory.mkdir(parents=True,mode=0o700 if relative!='var/cache/pacman/pkg' else 0o755)
for p in (ROOT/'etc/ssh').glob('ssh_host_*'):
 if p.is_file():p.unlink()
for relative in ['etc/machine-id','var/lib/systemd/random-seed','root/.bash_history','var/log/recomputer-keyring.log']:
 p=ROOT/relative
 if p.is_symlink():p.unlink()
 if relative=='etc/machine-id':p.write_bytes(b'')
 else:p.unlink(missing_ok=True)
for relative,target in [('var/lib/dbus/machine-id','/etc/machine-id'),('etc/resolv.conf','/run/systemd/resolve/stub-resolv.conf')]:
 p=ROOT/relative
 if p.exists() or p.is_symlink():p.unlink()
 p.parent.mkdir(parents=True,exist_ok=True);p.symlink_to(target)
shadow=(ROOT/'etc/shadow').read_text().splitlines()
assert next(s.split(':')[1] for s in shadow if s.startswith('root:')).startswith('!')
assert all(not s.split(':')[1] or s.split(':')[1].startswith(('!','*')) for s in shadow)
assert not any(s.split(':')[2]=='1000' for s in (ROOT/'etc/passwd').read_text().splitlines())
assert not list((ROOT/'etc/NetworkManager/system-connections').glob('*'))
assert (ROOT/'etc/systemd/system/default.target').readlink()==Path('/usr/lib/systemd/system/multi-user.target')
assert (ROOT/'etc/systemd/system/greetd.service').readlink()==Path('/dev/null')
assert (ROOT/'etc/systemd/system/systemd-networkd.service').readlink()==Path('/dev/null')
assert (ROOT/'etc/systemd/system/multi-user.target.wants/NetworkManager.service').is_symlink()
assert 'no_autologin' not in (ROOT/'etc/greetd/config.toml').read_text() # parsed below
import tomllib
assert 'initial_session' not in tomllib.loads((ROOT/'etc/greetd/config.toml').read_text())
# The integrated disk gets fresh identities; no collision with the base image.
layout=OUT/'layout.json'
if layout.exists():plan=json.loads(layout.read_text())
else:
 plan=json.loads((BASE/'artifacts/2026-12-09-omarchy-prototype/layout.json').read_text())
 plan['image_name']='rk3576-omarchy-core-20261209.img'
 plan.update({key:str(uuid.uuid4()) for key in ['disk_guid','boot_guid','root_guid','boot_uuid','root_uuid']})
 layout.write_text(json.dumps(plan,indent=2))
for path in ['boot/armbianEnv.txt','boot/armbianEnv.txt.dist','boot/armbianEnv.gpu-test.example']:
 p=ROOT/path;text=p.read_text()
 lines=[('rootdev=UUID='+plan['root_uuid']) if line.startswith('rootdev=') else line for line in text.splitlines()]
 p.write_bytes(('\n'.join(lines)+'\n').encode())
(ROOT/'etc/fstab').write_bytes((f"UUID={plan['root_uuid']} / ext4 defaults,noatime 0 1\nUUID={plan['boot_uuid']} /boot ext4 defaults,noatime 0 2\n").encode())
assert 'module_blacklist=panfrost' in (ROOT/'boot/armbianEnv.txt').read_text()
assert (ROOT/'boot/armbianEnv.txt').read_bytes()==(ROOT/'boot/armbianEnv.txt.dist').read_bytes()
units=['recomputer-firstboot.service','recomputer-ssh-hostkeys.service','sshd.service','NetworkManager.service','systemd-resolved.service']
subprocess.run(['systemd-analyze','--man=no','--root='+str(ROOT),'verify',*units],check=True,stdout=(OUT/'logs/systemd-unit-verification.txt').open('w'),stderr=subprocess.STDOUT)
subprocess.run(['bash','-n',str(ROOT/'usr/local/sbin/recomputer-firstboot')],check=True)
for name in ['recomputer-omarchy-user-setup','recomputer-start-omarchy']:
 subprocess.run(['bash','-n',str(ROOT/'usr/local/bin'/name)],check=True)
result={'omarchy_core_installed':True,'matched_version':'4.6.0','upstream_release_payload_checked':True,'official_user_setup_tested':True,'hyprland_lua_config_parses':True,'arm_core_binaries_execute':True,'shared_libraries_resolved':True,'networkmanager_enabled_networkd_masked':True,'dhcp_hardware_tested':False,'safe_console_default':True,'original_dtb_and_panfrost_blacklist_default':True,'initramfs_excludes_gpu_and_generic_encryption_hooks':True,'bsp_package_integrity_passed':True,'settings_post_install_recovered_and_passed':True,'shell_only_container_module_reload_skipped':True,'unit_syntax_and_dependencies_passed':True,'prototype_update_guard_transaction_tested':True,'no_preconfigured_owner_or_password':True,'machine_id_and_ssh_keys_cleared':True,'pacman_private_key_regenerated_on_first_boot':True,'full_application_catalog_installed':False,'hardware_boot_tested':False,'gpu_rendering_tested':False,'desktop_session_started':False}
(OUT/'software-and-startup-verification.json').write_text(json.dumps(result,indent=2))
(WORK/'rootfs-finalized').touch()
print('INTEGRATED_ROOTFS_SOFTWARE_STARTUP_AND_IDENTITY_CHECKS_PASSED')
