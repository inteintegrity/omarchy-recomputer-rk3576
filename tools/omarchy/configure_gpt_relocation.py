from pathlib import Path
import shutil,json,subprocess
base=Path('/mnt/d/rk3576/Omarchy');root=Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
assert (root.parent/'task-id').read_text().strip()=='recomputer-omarchy-live-20261210'
target=root/'usr/local/libexec/recomputer-fix-gpt'
shutil.copyfile(base/'tools/omarchy/recomputer_fix_gpt.py',target);target.chmod(0o755)
unit=root/'etc/systemd/system/recomputer-gpt-location.service'
unit.write_text('[Unit]\nDescription=Correct SD image backup GPT location\nAfter=local-fs.target\nBefore=recomputer-firstboot.service\n[Service]\nType=oneshot\nExecStart=/usr/bin/python3 /usr/local/libexec/recomputer-fix-gpt\n[Install]\nWantedBy=multi-user.target\n')
subprocess.run(['systemctl','--root',str(root),'enable','recomputer-gpt-location.service'],check=True)
subprocess.run(['systemd-analyze','--root='+str(root),'--man=no','verify','recomputer-gpt-location.service'],check=True)
p=root/'etc/recomputer-omarchy.json';profile=json.loads(p.read_text());profile['gpt_backup_relocation_on_boot']=True;p.write_text(json.dumps(profile,indent=2)+'\n')
print('GPT_METADATA_FIRSTBOOT_REPAIR_PREPARED')

