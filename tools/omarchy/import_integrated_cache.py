from pathlib import Path
import hashlib,json,shutil
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-integrated'
WORK=Path('/var/tmp/recomputer-omarchy-integrated-20261209')
assert (WORK/'task-id').read_text().strip()=='recomputer-omarchy-integrated-20261209'
plan=json.loads((OUT/'download-plan.json').read_text())
manifest=json.loads((OUT/'download-cache.json').read_text())
assert manifest['complete'] and manifest['count']==plan['count']
for item in manifest['packages']:
 name=item['filename'];assert Path(name).name==name and '\\' not in name
 source=OUT/'downloads/arm-packages-by-sha256'/item['storage']
 assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==item['sha256']
 shutil.copyfile(source,WORK/'package-cache'/name)
 shutil.copyfile(source.with_suffix('.sig'),WORK/'package-cache'/(name+'.sig'))
print('INTEGRATED_PACKAGE_CACHE_IMPORTED',manifest['count'])
