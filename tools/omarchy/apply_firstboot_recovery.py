"""Repair first-boot clock/keyring handling and dependent-service recovery."""
from pathlib import Path
import argparse,json,os,shutil,subprocess,time
parser=argparse.ArgumentParser()
parser.add_argument('--root',required=True)
parser.add_argument('--seed-clock',action='store_true')
a=parser.parse_args();root=Path(a.root).resolve()
assert os.name=='posix' and os.geteuid()==0
profile_path=root/'etc/recomputer-omarchy.json'
profile=json.loads(profile_path.read_text())
assert profile['profile']=='rk3576-omarchy-desktop-20261210'
assert root==Path('/') or root==Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
script=root/'usr/local/sbin/recomputer-firstboot'
unit=root/'etc/systemd/system/recomputer-firstboot.service'
if root==Path('/'):
 backup=root/'var/backups/recomputer-gui-20261210';backup.mkdir(mode=0o700,parents=True,exist_ok=True)
 for src in [script,unit]:
  dest=backup/src.name
  if not dest.exists():shutil.copy2(src,dest)
old=script.read_text()
start=old.find('if ! test -f /etc/pacman.d/gnupg/trustdb.gpg; then')
if start>=0:
 end=old.index('\nfi',start)+3
 new='''if ! test -f "$STATE/keyring-ready"; then
    printf 'Initializing package signing keys...\\n'
    pacman-key --init >/var/log/recomputer-keyring.log 2>&1
    pacman-key --populate archlinuxarm omarchy >>/var/log/recomputer-keyring.log 2>&1
    touch "$STATE/keyring-ready"
fi'''
 old=old[:start]+new+old[end:]
assert 'touch "$STATE/keyring-ready"' in old
script.write_text(old);script.chmod(0o755)
text=unit.read_text()
text=text.replace('After=local-fs.target systemd-user-sessions.service\n','After=local-fs.target systemd-user-sessions.service time-set.target\n')
text=text.replace('Wants=systemd-user-sessions.service\n','Wants=systemd-user-sessions.service systemd-timesyncd.service time-set.target\n')
post='ExecStartPost=/usr/local/libexec/recomputer-firstboot-ready'
if post not in text:text=text.replace('ExecStart=/usr/local/sbin/recomputer-firstboot\n','ExecStart=/usr/local/sbin/recomputer-firstboot\n'+post+'\n')
unit.write_text(text)
helper=root/'usr/local/libexec/recomputer-firstboot-ready';helper.parent.mkdir(parents=True,exist_ok=True)
helper.write_text('''#!/usr/bin/env bash
set -euo pipefail
test -s /var/lib/recomputer-firstboot/owner-created || exit 0
read -r owner </var/lib/recomputer-firstboot/owner-created
test "$(id -u "$owner")" = 1000
# Retry jobs skipped when firstboot previously failed. Do not wait on this unit.
systemctl reset-failed sshd.service greetd.service || true
systemctl --no-block start sshd.service greetd.service
''');helper.chmod(0o755)
if a.seed_clock:
 clock=root/'var/lib/systemd/timesync/clock';clock.parent.mkdir(parents=True,exist_ok=True)
 fields=next(x.split(':') for x in (root/'etc/passwd').read_text().splitlines() if x.startswith('systemd-timesync:'))
 clock.touch();os.chown(clock.parent,int(fields[2]),int(fields[3]));os.chown(clock,int(fields[2]),int(fields[3]))
 epoch=max(int(time.time()),int((root/'usr/share/pacman/keyrings/omarchy.gpg').stat().st_mtime))
 os.utime(clock,(epoch,epoch))
profile['firstboot_recovery_revision']='r2-clock-keyring-service-retry'
profile_path.write_text(json.dumps(profile,indent=2)+'\n')
for path in [script,helper]:subprocess.run(['bash','-n',str(path)],check=True)
if root!=Path('/'):
 subprocess.run(['systemctl','--root',str(root),'enable','systemd-timesyncd.service'],check=True,capture_output=True)
 subprocess.run(['systemd-analyze','--man=no','--root='+str(root),'verify','recomputer-firstboot.service','greetd.service','sshd.service'],check=True)
else:subprocess.run(['systemctl','daemon-reload'],check=True)
print('FIRSTBOOT_RECOVERY_PATCH_APPLIED',str(root))

