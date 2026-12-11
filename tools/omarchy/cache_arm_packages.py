"""Host-side parallel downloads, content-addressed for Windows-safe filenames."""
from pathlib import Path
import argparse,shutil
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
import base64,hashlib,json,time,urllib.request

BASE=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();parser.add_argument('--integrated',action='store_true');args=parser.parse_args()
OUT=BASE/('artifacts/2026-12-09-omarchy-integrated' if args.integrated else 'artifacts/2026-12-09-omarchy-prototype')
CACHE=OUT/'downloads/arm-packages-by-sha256';CACHE.mkdir(parents=True,exist_ok=True)
plan=json.loads((OUT/'download-plan.json').read_text())
def fetch(item):
    digest=item['sha256'];assert len(digest)==64 and all(c in '0123456789abcdef' for c in digest)
    final=CACHE/(digest+'.pkg');partial=CACHE/(digest+'.partial')
    previous=BASE/'artifacts/2026-12-09-omarchy-prototype/downloads/arm-packages-by-sha256'/(digest+'.pkg')
    if args.integrated and not final.exists() and previous.exists():
        assert hashlib.file_digest(previous.open('rb'),'sha256').hexdigest()==digest
        shutil.copyfile(previous,final)
    good=final.exists() and final.stat().st_size==item['bytes'] and hashlib.file_digest(final.open('rb'),'sha256').hexdigest()==digest
    if not good:
        for attempt in range(3):
            try:
                h=hashlib.sha256();size=0
                request=urllib.request.Request(item['url'],headers={'User-Agent':'RK3576-offline-package-cache/1.0'})
                with urllib.request.urlopen(request,timeout=45) as response,partial.open('wb') as target:
                    while chunk:=response.read(1024*1024):target.write(chunk);h.update(chunk);size+=len(chunk)
                assert size==item['bytes'] and h.hexdigest()==digest,'Package content differs from target repository metadata'
                partial.replace(final);break
            except Exception:
                if attempt==2:raise
                time.sleep(attempt+1)
    signature=CACHE/(digest+'.sig')
    if item['signature_base64']:
        signature.write_bytes(base64.b64decode(item['signature_base64']))
    elif not signature.exists():
        with urllib.request.urlopen(item['url']+'.sig',timeout=30) as response:signature.write_bytes(response.read(8192))
    assert 64<signature.stat().st_size<8192
    return {'name':item['name'],'filename':item['filename'],'sha256':digest,'bytes':item['bytes'],'storage':final.name,'signature':signature.name,'sha256_verified':True}
started=time.monotonic();results=[]
with ThreadPoolExecutor(max_workers=8) as pool:
    pending={pool.submit(fetch,item) for item in plan['packages']}
    while pending:
        done,pending=wait(pending,timeout=15,return_when=FIRST_COMPLETED)
        for future in done:results.append(future.result())
        if not pending or time.monotonic()-started>15:
            print(f"ARM package cache {len(results)}/{plan['count']}, {sum(x['bytes'] for x in results)/1024**2:.0f}/{plan['bytes']/1024**2:.0f} MiB verified",flush=True)
            started=time.monotonic()
assert len(results)==plan['count']
manifest={'complete':True,'packages':sorted(results,key=lambda x:x['name']),'count':len(results),'bytes':sum(x['bytes'] for x in results),'package_signatures_to_be_verified_by_target_pacman':True}
(OUT/'download-cache.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('ALL_ARM_PACKAGES_CACHED_AND_SHA256_VERIFIED')
