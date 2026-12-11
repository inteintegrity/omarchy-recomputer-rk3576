"""Configure the task-owned Arch ARM root only, never a physical device."""
from pathlib import Path
import json,os,shutil,subprocess,uuid

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
WORK=Path('/var/tmp/recomputer-omarchy-20261209')
ROOT=WORK/'rootfs'
assert os.name=='posix' and (WORK/'task-id').read_text().strip()=='recomputer-rk3576-vendor-offline-20261209'
assert (WORK/'packages-installed').is_file() and ROOT.resolve()==Path('/var/tmp/recomputer-omarchy-20261209/rootfs')
def write(path,content,mode=0o644):
    p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
    if p.is_symlink():p.unlink()
    p.write_bytes(content.encode('utf-8'));p.chmod(mode)
def inside(*args):
    return subprocess.run(['chroot',str(ROOT),*args],env={**os.environ,'QEMU_CPU':'cortex-a72'},check=True,text=True,capture_output=True).stdout
plan_path=OUT/'layout.json'
if plan_path.exists():plan=json.loads(plan_path.read_text())
else:
    plan={'image_name':'rk3576-archarm-vendor-bringup-20261209.img','image_bytes':8*1024**3,'kernel_release':'6.1.172-vendor-rk35xx','boot_start':32768,'boot_sectors':1048576,'root_start':1081344,'root_sectors':8*1024**3//512-2048-1081344}
    plan.update({key:str(uuid.uuid4()) for key in ['disk_guid','boot_guid','root_guid','boot_uuid','root_uuid']})
    plan_path.write_text(json.dumps(plan,indent=2))
assert plan['kernel_release']=='6.1.172-vendor-rk35xx'
# Remove the factory normal account from this freshly downloaded rootfs.
if any(line.split(':')[0]=='alarm' for line in (ROOT/'etc/passwd').read_text().splitlines()):inside('/usr/bin/userdel','-r','alarm')
shadow=[]
for line in (ROOT/'etc/shadow').read_text().splitlines():
    fields=line.split(':')
    if fields[0]=='root':fields[1]='!'
    shadow.append(':'.join(fields))
write('etc/shadow','\n'.join(shadow)+'\n',0o600)
write('etc/hostname','rk3576-archarm-bringup\n')
write('etc/recomputer-prototype.json',json.dumps({'profile':'rk3576-vendor-offline-20261209','purpose':'Safe console and GPU bringup; not a completed Omarchy port','kernel':'6.1.172-vendor-rk35xx','hardware_tested':False},indent=2)+'\n')
write('etc/hosts','127.0.0.1 localhost\n::1 localhost\n')
write('etc/fstab',f"UUID={plan['root_uuid']} / ext4 defaults,noatime 0 1\nUUID={plan['boot_uuid']} /boot ext4 defaults,noatime 0 2\n")
write('etc/modprobe.d/99-rk3576-bringup-safe.conf','# Hardware GPU validation is pending. Manual loading is a separate controlled test.\nblacklist panfrost\n')
write('etc/systemd/network/20-recomputer-wired.network','[Match]\nName=end* en* eth*\n\n[Network]\nDHCP=yes\nIPv6AcceptRA=yes\n')
write('etc/ssh/sshd_config.d/00-recomputer-bringup.conf','PermitRootLogin no\nPasswordAuthentication yes\nAllowGroups wheel\n')
write('etc/ssh/sshd_config','Include /etc/ssh/sshd_config.d/*.conf\nUsePAM yes\nAuthorizedKeysFile .ssh/authorized_keys\nSubsystem sftp internal-sftp\n')
write('etc/sudoers.d/10-recomputer-wheel','%wheel ALL=(ALL:ALL) ALL\n',0o440)
firstboot=(BASE/'tools/recomputer_firstboot.sh').read_text()
firstboot=firstboot.replace('Deepin 25 | Seeed reComputer RK3576','Arch Linux ARM | RK3576 vendor bringup')
firstboot=firstboot.replace('Create your account to continue to the desktop.','Create your account to continue to the console.')
firstboot=firstboot.replace('sudo adm audio video render netdev','wheel audio video render')
firstboot=firstboot.replace('Starting the Deepin login screen...','Starting the console login...')
firstboot=firstboot.replace("printf '\\nDeepin", "printf '\\nArch Linux ARM")
key_setup='''if ! test -f /etc/pacman.d/gnupg/trustdb.gpg; then
    printf 'Initializing package signing keys...\\n'
    pacman-key --init >/var/log/recomputer-keyring.log 2>&1
    pacman-key --populate archlinuxarm >>/var/log/recomputer-keyring.log 2>&1
fi
'''
firstboot=firstboot.replace("if command -v chvt",key_setup+"if command -v chvt",1)
write('usr/local/sbin/recomputer-firstboot',firstboot,0o755)
unit=(BASE/'tools/recomputer-firstboot.service').read_text().replace('Before=lightdm.service ssh.service getty@tty1.service','Before=sshd.service getty@tty1.service')
write('etc/systemd/system/recomputer-firstboot.service',unit)
write('etc/systemd/system/recomputer-ssh-hostkeys.service','''[Unit]
Description=Generate unique SSH host keys after owner setup
After=recomputer-firstboot.service
Before=sshd.service
ConditionPathExists=/var/lib/recomputer-firstboot/owner-created
[Service]
Type=oneshot
ExecStart=/usr/bin/ssh-keygen -A
RemainAfterExit=yes
''')
write('etc/systemd/system/sshd.service.d/10-owner-required.conf','''[Unit]
After=recomputer-firstboot.service recomputer-ssh-hostkeys.service
Requires=recomputer-ssh-hostkeys.service
ConditionPathExists=/var/lib/recomputer-firstboot/owner-created
''')
for service in ['systemd-networkd','systemd-resolved','sshd','recomputer-firstboot']:
    subprocess.run(['systemctl','--root',str(ROOT),'enable',service],check=True,capture_output=True)
subprocess.run(['systemctl','--root',str(ROOT),'set-default','multi-user.target'],check=True,capture_output=True)
socket=ROOT/'etc/systemd/system/sshd.socket'
if socket.is_symlink():socket.unlink()
socket.symlink_to('/dev/null')
resolv=ROOT/'etc/resolv.conf'
if resolv.exists() or resolv.is_symlink():resolv.unlink()
resolv.symlink_to('/run/systemd/resolve/stub-resolv.conf')
boot=ROOT/'boot'
for name in ['boot.cmd','boot.scr']:
    shutil.copyfile(BASE.parent/'Deepin/artifacts/2026-12-03-rk3576/kernel-bundle/assets'/name,boot/name)
env=f'''verbosity=4
bootlogo=false
console=both
rootdev=UUID={plan['root_uuid']}
rootfstype=ext4
fdtfile=rockchip/rk3576-recomputer-rk3576-devkit.dtb
eeprom_dtb_select=off
docker_optimizations=off
extraargs=rw pcie_aspm=off plymouth.enable=0 module_blacklist=panfrost modprobe.blacklist=panfrost firmware_class.path=/usr/lib/firmware/vendor-rk3576
'''
write('boot/armbianEnv.txt',env)
write('boot/armbianEnv.txt.dist',env)
candidate=env.replace('rk3576-recomputer-rk3576-devkit.dtb','rk3576-recomputer-rk3576-devkit-gpu-supply-candidate.dtb').replace('module_blacklist=panfrost ','').replace('extraargs=rw ','extraargs=panic=15 rw ')
write('boot/armbianEnv.gpu-test.example',candidate)
write('usr/local/bin/recomputer-gpu-inventory',(BASE/'tools/omarchy/gpu-inventory.sh').read_text(),0o755)
inside('/usr/bin/visudo','-c')
(WORK/'configured').touch()
(OUT/'rootfs-configuration.json').write_text(json.dumps({'safe_console_default':True,'panfrost_autoload_blocked':True,'original_dtb_default':True,'candidate_dtb_separate':True,'owner_setup_on_tty1':True,'no_factory_normal_account':True,'root_locked':True,'ssh_after_owner_only':True,'vendor_firmware_namespaced':True,'physical_device_access':False},indent=2))
print('ROOTFS_CONFIGURATION_PREPARED')
