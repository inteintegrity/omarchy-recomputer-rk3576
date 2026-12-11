"""Validate archived FDT references and save a research-only overlay proposal."""
from pathlib import Path
import hashlib,json,struct

BASE=Path(__file__).resolve().parents[1]
OUT=BASE/'artifacts/2026-12-08-omarchy-research'
dtb=BASE.parent/'Deepin/artifacts/2026-12-03-rk3576/kernel-bundle/assets/rk3576-recomputer-rk3576-devkit.dtb'
data=dtb.read_bytes()
magic,total,off_struct,off_strings,off_reserve,version,last_comp,bootcpu,size_strings,size_struct=struct.unpack_from('>10I',data)
assert magic==0xd00dfeed and total<=len(data)
strings=data[off_strings:off_strings+size_strings]
nodes={};stack=[];i=off_struct
def cstr(buf,start):
    end=buf.index(b'\0',start)
    return buf[start:end].decode('utf-8'),end+1
def align(n):return (n+3)&~3
while i<off_struct+size_struct:
    token=struct.unpack_from('>I',data,i)[0];i+=4
    if token==1:
        name,i=cstr(data,i);i=align(i);stack.append(name)
        current='/'+('/'.join(stack[1:]));nodes.setdefault(current,{})
    elif token==2:stack.pop()
    elif token==3:
        length,nameoff=struct.unpack_from('>II',data,i);i+=8
        name,_=cstr(strings,nameoff)
        nodes['/'+('/'.join(stack[1:]))][name]=data[i:i+length];i=align(i+length)
    elif token==4:continue
    elif token==9:break
    else:raise ValueError('Unexpected FDT token '+str(token))
assert not stack
power_path='/power-management@27380000/power-controller'
gpu=nodes['/gpu@27800000'];power=nodes[power_path]
supply=struct.unpack('>I',gpu['mali-supply'])[0]
reg_path,reg=next((p,n) for p,n in nodes.items() if n.get('phandle')==struct.pack('>I',supply))
assert reg['regulator-name']==b'vdd_gpu_s0\0'
assert 'regulator-boot-on' in reg and 'regulator-always-on' not in reg
assert 'gpu-supply' not in power
assert nodes['/__symbols__']['power'].rstrip(b'\0').decode()==power_path
assert nodes['/__symbols__']['vdd_gpu_s0'].rstrip(b'\0').decode()==reg_path
snapshot_sources=json.loads((OUT/'sources.json').read_text(encoding='utf-8'))
vendor=next(x for x in snapshot_sources if x['repository']=='armbian/linux-rockchip' and x['path'].endswith('pm_domains.c'))
source=Path(vendor['local']).read_text(encoding='utf-8')
assert 'devm_regulator_get_optional(pd->pmu->dev,' in source
assert 'genpd->name' in source and 'regulator_enable(pd->supply)' in source
report={
    'status':'research candidate, not compiled or hardware tested',
    'board_or_image_changes':False,
    'archived_dtb_sha256':hashlib.sha256(data).hexdigest(),
    'archived_dtb_bytes':len(data),
    'power_controller_path':power_path,
    'power_controller_compatible':power['compatible'].replace(b'\0',b' ').decode().strip(),
    'missing_property':'gpu-supply',
    'existing_gpu_supply_property':'mali-supply',
    'gpu_regulator_path':reg_path,
    'gpu_regulator_phandle':supply,
    'regulator_boot_on':True,'regulator_always_on':False,
    'required_overlay_symbols_verified':['power','vdd_gpu_s0'],
    'runtime_failure_evidence':{'rail_disabled_seconds':50.558243,'gpu_supply_lookup_failed_seconds':147.853371,'gpu_ack_failed_seconds':147.863433,'panic_seconds':147.863463,'supply_lookup_node':power_path},
    'vendor_source':vendor['source'],
    'source_caveat':'Pinned public rk-6.1-rkr5.1 snapshot is 6.1.115, not proven to be the exact build source of installed 6.1.172. Actual 6.1.172 pstore independently confirms the same parent-node gpu-supply lookup.',
    'mainline_patch_caveat':'Mainline uses child-domain domain-supply plus need_regulator; those edits cannot be applied literally to this vendor driver.'}
(OUT/'assessment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
overlay='''// Research candidate only: NOT compiled, deployed, or hardware tested.
// Vendor Rockchip 6.1 PM domain driver reads gpu-supply on &power.
// This is not the mainline child-domain domain-supply interface.
/dts-v1/;
/plugin/;

/ {
    fragment@0 {
        target = <&power>;
        __overlay__ {
            gpu-supply = <&vdd_gpu_s0>;
        };
    };
};
'''
(OUT/'rk3576-gpu-domain-supply-candidate.dts').write_text(overlay,encoding='utf-8')
assert hashlib.sha256(dtb.read_bytes()).hexdigest()==report['archived_dtb_sha256']
print('Archived DTB parsed: correct power/regulator symbols; missing gpu-supply confirmed. Original unchanged. Candidate DTS saved, not compiled or deployed.')

