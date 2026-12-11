from pathlib import Path
import hashlib,json,struct
from fdt import decode

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
name='rk3576-recomputer-rk3576-devkit.dtb'
original=OUT/'bsp/dtb/original'/name
candidate=OUT/'bsp/dtb/candidate'/name
a,ar,ac=decode(original);b,br,bc=decode(candidate)
assert ar==br and ac==bc
assert b'rockchip,rk3576' in a['/']['compatible'].split(b'\0')
assert b'ReComputer RK3576' in a['/']['model']
assert a.keys()==b.keys()
diff=[]
for path in a:
    for prop in sorted(a[path].keys()|b[path].keys()):
        old=a[path].get(prop);new=b[path].get(prop)
        if old!=new:diff.append({'node':path,'property':prop,'before':None if old is None else old.hex(),'after':None if new is None else new.hex()})
supply=a['/gpu@27800000']['mali-supply']
expected=[{'node':'/power-management@27380000/power-controller','property':'gpu-supply','before':None,'after':supply.hex()}]
assert diff==expected,diff
phandle=struct.unpack('>I',supply)[0]
regulator=next(p for p,props in a.items() if props.get('phandle')==supply)
assert a[regulator]['regulator-name']==b'vdd_gpu_s0\0'
result={'semantic_diff':diff,'regulator_path':regulator,'phandle':phandle,'board_model':a['/']['model'].rstrip(b'\0').decode(),'compatible':a['/']['compatible'].rstrip(b'\0').decode().split('\0'),'memory_reservations_unchanged':True,'boot_cpu_unchanged':True,'original_sha256':hashlib.file_digest(original.open('rb'),'sha256').hexdigest(),'candidate_sha256':hashlib.file_digest(candidate.open('rb'),'sha256').hexdigest(),'compiled_overlay':True,'offline_overlay_application_passed':True,'hardware_tested':False}
assert result['original_sha256']=='824c586f940d2f323651979464881354b5e9d5d41b29d91e315df238a21852f0'
(OUT/'gpu-dtb-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print('GPU_DTB_OFFLINE_VALIDATION_PASSED: exactly one supply property added; no hardware execution.')
