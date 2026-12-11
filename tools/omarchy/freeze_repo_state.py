from pathlib import Path
import hashlib,json,shutil
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
WORK=Path('/var/tmp/recomputer-omarchy-20261209')
assert (WORK/'task-id').read_text().strip()=='recomputer-rk3576-vendor-offline-20261209'
plan=json.loads((OUT/'download-plan.json').read_text())
snapshot=OUT/'downloads/sync-db';snapshot.mkdir(exist_ok=True)
databases=[]
for name in ['core.db','extra.db','alarm.db']:
    source=WORK/'rootfs/var/lib/pacman/sync'/name
    target=snapshot/name
    shutil.copyfile(source,target)
    databases.append({'name':name,'sha256':hashlib.file_digest(target.open('rb'),'sha256').hexdigest(),'bytes':target.stat().st_size})
plan['sync_databases']=databases
plan['base_rootfs_sha256']=json.loads((OUT/'rootfs-source.json').read_text())['sha256']
(OUT/'download-plan.json').write_text(json.dumps(plan,indent=2))
print('Froze target repository databases for cache-backed rebuilds.')
