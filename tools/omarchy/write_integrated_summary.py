from pathlib import Path
import json
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-integrated'
software=json.loads((OUT/'software-and-startup-verification.json').read_text())
image=json.loads((OUT/'image-verification.json').read_text())
files=json.loads((OUT/'image-file-checks.json').read_text())
plan=json.loads((OUT/'download-plan.json').read_text())
assert software['hyprland_lua_config_parses'] and image['complete_gzip_decompression_hash_passed'] and files['omarchy_core_payload_in_image']
summary={'status':'OFFLINE_CORE_SOFTWARE_AND_STARTUP_INTEGRATION_VERIFIED','target':'Seeed reComputer RK3576 Dev Kit','image':Path(image['compressed']).name,'compressed_bytes':image['compressed_bytes'],'raw_bytes':image['raw_bytes'],'compressed_sha256':image['compressed_sha256'],'kernel':'6.1.172-vendor-rk35xx','omarchy':'4.6.0-1','new_or_upgraded_packages':plan['count'],'safe_console_default':True,'panfrost_blocked_by_default':True,'first_owner_required':True,'network':'NetworkManager + systemd-resolved, wired DHCP','full_preinstalled_application_catalog':False,'hardware_tested':False,'gpu_rendering_tested':False,'desktop_session_started':False,'board_accessed':False,'physical_sd_written':False,'deepin_release_changed':False,'published':False,'remaining':['Real first boot and wired DHCP','Controlled GPU candidate DTB testing and cold-boot stability','EGL/GBM and actual uwsm/Hyprland/Quickshell session','Graphical login handoff after GPU validation','Board-specific update, rollback, reset and optional expansion lifecycle']}
(OUT/'integration-summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
