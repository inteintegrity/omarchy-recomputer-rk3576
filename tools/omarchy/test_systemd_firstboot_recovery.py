"""Exercise actual systemd restart/dependency recovery in the build host."""
from pathlib import Path
import json,subprocess,time,shutil
work=Path('/run/omarchy-recovery-test-20261210')
assert not work.exists();work.mkdir()
main='omarchy-recovery-test-main.service';peer='omarchy-recovery-test-peer.service'
units=Path('/run/systemd/system')
script=work/'firstboot.sh'
script.write_text('#!/bin/bash\nif test ! -f /run/omarchy-recovery-test-20261210/attempted; then touch /run/omarchy-recovery-test-20261210/attempted; exit 1; fi\nexit 0\n');script.chmod(0o755)
for name in [main,peer]:assert not (units/name).exists()
(units/main).write_text('[Unit]\nStartLimitIntervalSec=0\n[Service]\nType=oneshot\nRemainAfterExit=yes\nExecStart=/run/omarchy-recovery-test-20261210/firstboot.sh\nExecStartPost=/usr/bin/systemctl --no-block start '+peer+'\nRestart=on-failure\nRestartSec=1\n')
(units/peer).write_text('[Unit]\nRequires='+main+'\nAfter='+main+'\n[Service]\nType=oneshot\nRemainAfterExit=yes\nExecStart=/usr/bin/touch /run/omarchy-recovery-test-20261210/peer-recovered\n')
try:
 subprocess.run(['systemctl','daemon-reload'],check=True)
 initial=subprocess.run(['systemctl','start',peer],capture_output=True,text=True)
 deadline=time.monotonic()+12
 while time.monotonic()<deadline and not (work/'peer-recovered').exists():time.sleep(0.2)
 assert initial.returncode!=0 and (work/'peer-recovered').exists()
 report={'initial_failure_exercised':True,'dependent_start_initially_failed':True,'oneshot_retried':True,'post_start_requeued_dependent':True,'dependent_recovered':True}
 Path('/mnt/d/rk3576/Omarchy/artifacts/2026-12-10-gui-repair/systemd-recovery-test.json').write_text(json.dumps(report,indent=2))
 print(json.dumps(report))
finally:
 subprocess.run(['systemctl','stop',peer,main],capture_output=True)
 subprocess.run(['systemctl','reset-failed',peer,main],capture_output=True)
 for name in [main,peer]:(units/name).unlink(missing_ok=True)
 subprocess.run(['systemctl','daemon-reload'],check=True)
 assert work.resolve()==Path('/run/omarchy-recovery-test-20261210')
 shutil.rmtree(work)

