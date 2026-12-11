from pathlib import Path
import json
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
RESEARCH=BASE/'artifacts/2026-12-08-omarchy-research/migration-plan'
audit=json.loads((RESEARCH/'package-audit.json').read_text(encoding='utf-8'))
assert audit['omarchy_source_tag']=='v4.6.0'
targets=[('neovim' if x['requested']=='nvim' else x['requested']) for x in audit['packages']]
assert len(targets)==183
stage=OUT/'omarchy-integration';stage.mkdir(exist_ok=True)
(stage/'arm-targets.txt').write_bytes(('\n'.join(targets)+'\n').encode())
(stage/'pacman-stable-aarch64.conf.reference').write_bytes((RESEARCH/'source-cache/upstream-aarch64-stable-tag.txt').read_bytes())
plan={'target':'Seeed reComputer RK3576 Dev Kit','route':'vendor 6.1.172 BSP + Arch Linux ARM + Omarchy aarch64','omarchy_version':'4.6.0','package_name_mapping':{'nvim':'neovim'},'package_target_count':183,'official_configuration_staged_only':True,'active_in_bringup_image':False,'automatic_gpu_loading':False,'gates_before_full_omarchy_install':['Real GPU binding and delayed-load stability','EGL/GBM and minimal Hyprland on actual RK3576','Version-paired Omarchy and settings packages','Board boot/update verification and first-owner lifecycle integration','Explicit handover from systemd-networkd to NetworkManager so both do not manage the same interface'],'hardware_test_passed':False,'published_image_changed':False}
(stage/'integration-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
print('Omarchy 4.6 ARM integration plan staged; it is not activated before hardware gates.')
