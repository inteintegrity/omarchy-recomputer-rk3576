from pathlib import Path
import hashlib,json,shutil
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
WORK=Path('/var/tmp/recomputer-omarchy-20261209')
assert (WORK/'task-id').read_text().strip()=='recomputer-rk3576-vendor-offline-20261209'
manifest=json.loads((OUT/'download-cache.json').read_text())
plan=json.loads((OUT/'download-plan.json').read_text())
assert manifest['complete'] and manifest['count']==plan['count']
if 'sync_databases' in plan:
    assert json.loads((OUT/'rootfs-source.json').read_text())['sha256']==plan['base_rootfs_sha256']
    destination=WORK/'rootfs/var/lib/pacman/sync';destination.mkdir(parents=True,exist_ok=True)
    for db in plan['sync_databases']:
        assert db['name'] in ['core.db','extra.db','alarm.db']
        source=OUT/'downloads/sync-db'/db['name']
        assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==db['sha256']
        shutil.copyfile(source,destination/db['name'])
cache=WORK/'package-cache';cache.mkdir(exist_ok=True)
for item in manifest['packages']:
    name=item['filename']
    assert Path(name).name==name and '/' not in name and '\\' not in name and '\0' not in name
    source=OUT/'downloads/arm-packages-by-sha256'/item['storage']
    assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==item['sha256']
    shutil.copyfile(source,cache/name)
    shutil.copyfile(source.with_suffix('.sig'),cache/(name+'.sig'))
print('Imported verified package cache to the task-owned Linux filesystem.')
