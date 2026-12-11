"""Stop only processes rooted in the approved test tree, then remove that tree."""
from pathlib import Path
import hashlib
import json
import os
import signal
import shutil
import subprocess
import time

work = Path('/media/root-rw/omarchy-live-20261210')
assert os.geteuid() == 0 and work.resolve() == work and not work.is_symlink()
assert (work / 'task-id').read_text().strip() == 'recomputer-omarchy-live-20261210'
boot = Path('/boot/armbianEnv.txt')
before_boot = hashlib.sha256(boot.read_bytes()).hexdigest()
allocated = int(subprocess.check_output(['du', '-s', '-B1', str(work)]).split()[0])


def test_processes():
    result = []
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        try:
            root = str((proc / 'root').readlink())
            if root != str(work) and not root.startswith(str(work) + '/'):
                continue
            result.append({'pid': int(proc.name), 'root': root,
                           'command': (proc / 'cmdline').read_bytes().replace(b'\0', b' ').decode('utf-8', 'replace')})
        except (OSError, PermissionError):
            continue
    return result


stopped = test_processes()
assert os.getpid() not in [item['pid'] for item in stopped]
for item in stopped:
    try:
        os.kill(item['pid'], signal.SIGTERM)
    except ProcessLookupError:
        pass
for attempt in range(20):
    if not test_processes():
        break
    time.sleep(0.25)
for item in test_processes():
    try:
        os.kill(item['pid'], signal.SIGKILL)
    except ProcessLookupError:
        pass
time.sleep(0.5)
assert not test_processes(), 'Test process is still alive'
mounts = subprocess.check_output(['findmnt', '-rn', '-o', 'TARGET'], text=True).splitlines()
assert not any(p == str(work) or p.startswith(str(work) + '/') for p in mounts)
assert work.resolve() == Path('/media/root-rw/omarchy-live-20261210')
shutil.rmtree(work)
assert not work.exists()
assert hashlib.sha256(boot.read_bytes()).hexdigest() == before_boot
report = {'deleted': str(work), 'released_allocated_bytes': allocated,
          'released_gib': round(allocated / 1024**3, 2), 'stopped_test_processes': stopped,
          'host_boot_config_unchanged': True, 'boot_config_sha256': before_boot}
print(json.dumps(report, indent=2), flush=True)
print(subprocess.check_output(['df', '-B1', '/media/root-rw'], text=True))
