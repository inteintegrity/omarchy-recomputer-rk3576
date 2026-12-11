"""Download a pinned local snapshot from the observed official HTTPS mirror."""
from pathlib import Path
import hashlib,json,time,urllib.request

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
CACHE=OUT/'downloads'
CACHE.mkdir(parents=True,exist_ok=True)
NAME='ArchLinuxARM-aarch64-latest.tar.gz'
MIRROR='https://mi.us.mirror.archlinuxarm.org/os/'
def get_small(name):
    with urllib.request.urlopen(MIRROR+name,timeout=30) as r:
        data=r.read(1024*1024)
    (CACHE/name).write_bytes(data)
    return data
expected=get_small(NAME+'.md5').decode().split()[0].lower()
assert len(expected)==32
get_small(NAME+'.sig')
target=CACHE/NAME
partial=CACHE/(NAME+'.partial')
if not target.exists():
    req=urllib.request.Request(MIRROR+NAME,headers={'User-Agent':'RK3576-offline-prototype/1.0'})
    with urllib.request.urlopen(req,timeout=60) as response,partial.open('wb') as output:
        length=int(response.headers['Content-Length'])
        assert 128*1024*1024<length<2*1024**3
        done=0;last=time.monotonic();started=last
        while chunk:=response.read(1024*1024):
            output.write(chunk);done+=len(chunk)
            if time.monotonic()-last>20:
                print(f'Rootfs download {done/1024**2:.0f}/{length/1024**2:.0f} MiB, {done/1024**2/(time.monotonic()-started):.1f} MiB/s',flush=True);last=time.monotonic()
        assert done==length
        modified=response.headers.get('Last-Modified')
    partial.replace(target)
else:modified=None
md5=hashlib.md5();sha=hashlib.sha256()
with target.open('rb') as stream:
    while chunk:=stream.read(4*1024*1024):md5.update(chunk);sha.update(chunk)
assert md5.hexdigest()==expected,'Published checksum differs; do not extract'
manifest={'file':str(target),'bytes':target.stat().st_size,'source':MIRROR+NAME,'last_modified':modified,'published_md5':expected,'md5_verified':True,'sha256':sha.hexdigest(),'signature_file':str(CACHE/(NAME+'.sig')),'signature_verified':False}
(OUT/'rootfs-source.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('ROOTFS_DOWNLOADED_AND_MD5_CHECKED '+sha.hexdigest(),flush=True)
