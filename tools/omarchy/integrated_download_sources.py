"""Download frozen package metadata and pinned upstream release, through host networking."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request, hashlib, json
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-integrated'
DEST=OUT/'sources';DEST.mkdir(parents=True,exist_ok=True)
COMMIT='1b37ae97a9c2f52ed8ad156182f6b6505175d10e'
sources={
 'omarchy-source.tar.gz':f'https://codeload.github.com/omacom/omarchy/tar.gz/{COMMIT}',
 'omarchy.db':'https://pkgs.omarchy.org/stable/aarch64/omarchy.db',
 'omarchy.gpg':'https://raw.githubusercontent.com/omacom/omarchy-pkgs/master/pkgbuilds/omarchy-keyring/omarchy.gpg',
}
for repo in ['core','extra','alarm']:
 sources[repo+'.db']=f'https://arm-stable-mirror.omarchy.org/aarch64/{repo}/{repo}.db'
def fetch(item):
 name,url=item;dest=DEST/name
 with urllib.request.urlopen(url,timeout=90) as response,dest.with_suffix(dest.suffix+'.partial').open('wb') as f:
  while block:=response.read(1024*1024):f.write(block)
 dest.with_suffix(dest.suffix+'.partial').replace(dest)
 return {'name':name,'url':url,'bytes':dest.stat().st_size,'sha256':hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()}
with ThreadPoolExecutor(max_workers=6) as pool: rows=list(pool.map(fetch,sources.items()))
(OUT/'source-manifest.json').write_text(json.dumps({'omarchy_commit':COMMIT,'downloads':rows},indent=2),encoding='utf-8')
for row in rows:print(row['name'],row['bytes'],row['sha256'],flush=True)
