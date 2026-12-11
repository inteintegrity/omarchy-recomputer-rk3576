from pathlib import Path
import hashlib,json,tarfile

BASE=Path(__file__).resolve().parents[2]
SOURCE=BASE.parent/'Deepin/artifacts/2026-12-03-rk3576'
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
OUT.mkdir(parents=True,exist_ok=True)
manifest=json.loads((SOURCE/'manifest.json').read_text(encoding='utf-8'))['artifacts']
files=['kernel-bundle/boot.tar.gz','kernel-bundle/modules.tar.gz','kernel-bundle/firmware.tar.gz','recovery/mmcblk1-boot-prefix.bin']
results=[]
for name in files:
    path=SOURCE/name
    digest=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
    assert path.stat().st_size==manifest[name]['bytes'] and digest==manifest[name]['sha256'],name
    results.append({'file':name,'bytes':path.stat().st_size,'sha256':digest,'verified':True})
    print('BSP verified '+name,flush=True)
assets={}
for name in ['Image','rk3576-recomputer-rk3576-devkit.dtb','boot.cmd','boot.scr','kernel.config']:
    path=SOURCE/'kernel-bundle/assets'/name
    assets[name]={'bytes':path.stat().st_size,'sha256':hashlib.file_digest(path.open('rb'),'sha256').hexdigest()}
assert assets['rk3576-recomputer-rk3576-devkit.dtb']['sha256']=='824c586f940d2f323651979464881354b5e9d5d41b29d91e315df238a21852f0'
with tarfile.open(SOURCE/'kernel-bundle/modules.tar.gz','r:gz') as tar:
    members=tar.getnames()
    assert any(x.startswith('6.1.172-vendor-rk35xx/') and x.endswith('/panfrost.ko') for x in members)
    root_names=sorted(set(x.split('/')[0] for x in members))
(OUT/'bsp-verification.json').write_text(json.dumps({'kernel_release':'6.1.172-vendor-rk35xx','source':str(SOURCE),'archives':results,'assets':assets,'module_archive_roots':root_names,'physical_device_access':False},indent=2),encoding='utf-8')
print('BSP_VERIFICATION_PASSED')
