from pathlib import Path
import base64,hashlib,json,urllib.request,time

OUT=Path(__file__).resolve().parents[1]/'artifacts/2026-12-08-omarchy-research'
OUT.mkdir(parents=True,exist_ok=True)
headers={'User-Agent':'RK3576-source-review/1.0','Accept':'application/vnd.github+json'}
def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=30) as r:return r.read()
        except urllib.error.HTTPError:raise
        except OSError:
            if attempt==2:raise
            time.sleep(attempt+1)
def api(path):return json.loads(get('https://api.github.com/'+path))
manifest=[]
def fetch(repo,ref,paths):
    commit=api(f'repos/{repo}/commits/{ref}')
    sha=commit['sha']
    folder=OUT/repo.replace('/','__')
    folder.mkdir(exist_ok=True)
    if repo=='gregordinary/patches':
        entries=api(f'repos/{repo}/contents/rk3576/kernel?ref={sha}')
        paths=list(paths)+[e['path'] for e in entries if e['name'].startswith(('100-','101-'))]
    for path in paths:
        url=f'https://raw.githubusercontent.com/{repo}/{sha}/{path}'
        item=api(f'repos/{repo}/contents/{path}?ref={sha}')
        assert item['encoding']=='base64'
        body=base64.b64decode(item['content'])
        dest=folder/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(body)
        manifest.append({'repository':repo,'revision':sha,'commit_date':commit['commit']['committer']['date'],'path':path,'source':url,'local':str(dest),'sha256':hashlib.sha256(body).hexdigest()})
    (OUT/'sources.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(repo+': '+sha[:12]+' ('+str(len(paths))+' files)',flush=True)
fetch('gregordinary/patches','main',['rk3576/README.md'])
fetch('gregordinary/device-ref','main',['rk3576/corrections-and-gotchas.md','rk3576/video-reference.md'])
fetch('armbian/linux-rockchip','rk-6.1-rkr5.1',['Makefile','drivers/soc/rockchip/pm_domains.c','drivers/gpu/drm/panfrost/panfrost_drv.c','drivers/gpu/drm/panfrost/panfrost_device.c','drivers/gpu/drm/panfrost/panfrost_devfreq.c','drivers/base/platform.c','arch/arm64/boot/dts/rockchip/rk3576.dtsi'])
fetch('jacobchencc/panfrost','main',['README.md'])
fetch('inteintegrity/omarchy-pi-raspberry-pi5','main',['README.md','BUILD-INFO.txt','docs/verification.md'])
fetch('vincenth19/omarchy-pi','main',['README.md','docs/PORTING.md'])
print('Pinned source snapshots saved; no downloaded code was executed.')
