"""Delete only the six explicitly approved WSL intermediates after validation."""
from pathlib import Path
import hashlib
import argparse
import json
import os
import shutil
import subprocess
import time

BASE = Path('/mnt/d/rk3576/Omarchy')
parser=argparse.ArgumentParser()
parser.add_argument('--report-dir',default=str(BASE/'artifacts/2026-12-10-cleanup'))
options=parser.parse_args()
OUT=Path(options.report_dir).resolve()
assert OUT.is_relative_to(BASE/'artifacts') and not OUT.is_symlink()
OUT.mkdir(parents=True,exist_ok=True)
assert os.name == 'posix'
groups = [
    ('/var/tmp/recomputer-omarchy-live-20261210', 'recomputer-omarchy-live-20261210',
     '2026-12-10-omarchy-live', 'rk3576-omarchy-desktop-20261210.img'),
    ('/var/tmp/recomputer-omarchy-integrated-20261209', 'recomputer-omarchy-integrated-20261209',
     '2026-12-09-omarchy-integrated', 'rk3576-omarchy-core-20261209.img'),
    ('/var/tmp/recomputer-omarchy-20261209', 'recomputer-rk3576-vendor-offline-20261209',
     '2026-12-09-omarchy-prototype', 'rk3576-archarm-vendor-bringup-20261209.img'),
]
targets = []
archives = []
for directory, token, artifact, name in groups:
    work = Path(directory)
    assert work.resolve() == work and not work.is_symlink()
    assert (work / 'task-id').read_text().strip() == token
    assert (work / 'rootfs').is_dir()
    source = BASE / 'artifacts' / artifact
    archive = source / (name + '.gz')
    expected = archive.with_name(archive.name + '.sha256').read_text().split()[0]
    actual = hashlib.file_digest(archive.open('rb'), 'sha256').hexdigest()
    assert expected == actual, str(archive)
    record = json.loads((source / 'image-verification.json').read_text())
    assert record['complete_gzip_decompression_hash_passed']
    assert record['compressed_sha256'] == actual
    archives.append({'file': str(archive), 'sha256': actual, 'verified': True})
    for target in [work / 'partitions', work / name]:
        assert target.resolve() == target and target.parent == work and not target.is_symlink()
        if target.exists():
            allocated = int(subprocess.check_output(['du', '-s', '-B1', str(target)]).split()[0])
            targets.append({'path': str(target), 'allocated_bytes': allocated, 'is_directory': target.is_dir()})

mounts = subprocess.check_output(['findmnt', '-rn', '-o', 'TARGET'], text=True).splitlines()
for target in targets:
    prefix = target['path']
    assert not any(path == prefix or path.startswith(prefix + '/') for path in mounts), prefix
    if target['is_directory']:
        for path in Path(prefix).rglob('*'):
            assert not path.is_symlink(), str(path)
    # A live process must not have any approved target open or as its root/cwd.
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit():
            continue
        links = [proc / 'cwd', proc / 'root']
        try:
            links += list((proc / 'fd').iterdir())
        except (OSError, PermissionError):
            pass
        for link in links:
            try:
                value = str(link.readlink())
            except (OSError, PermissionError):
                continue
            assert value != prefix and not value.startswith(prefix + '/'), (proc.name, str(link), value)

report = {'authorized_scope': 'Approved Omarchy raw images and partition intermediates only',
          'retained_archives': archives, 'planned': targets, 'deleted': [], 'rootfs_trees_retained': True}
path = OUT / 'wsl-cleanup.json'
path.write_text(json.dumps(report, indent=2))
for target in targets:
    p = Path(target['path'])
    if target['is_directory']:
        shutil.rmtree(p)
    else:
        p.unlink()
    assert not p.exists()
    report['deleted'].append(target)
    path.write_text(json.dumps(report, indent=2))
report['released_allocated_bytes'] = sum(item['allocated_bytes'] for item in report['deleted'])
report['released_gib'] = round(report['released_allocated_bytes'] / 1024**3, 2)
report['completed_unix'] = time.time()
path.write_text(json.dumps(report, indent=2))
print(json.dumps({'deleted_targets': len(report['deleted']), 'released_gib': report['released_gib'],
                  'rootfs_trees_retained': True}), flush=True)
