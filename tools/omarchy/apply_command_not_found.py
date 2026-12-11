"""Install the on-demand AI CLI installer hook for interactive bash shells."""
from pathlib import Path
import argparse,json,os
p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args()
root=Path(a.root).resolve()
assert os.name=='posix' and os.geteuid()==0
assert root==Path('/') or root==Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
profile_path=root/'etc/recomputer-omarchy.json';profile=json.loads(profile_path.read_text())
assert profile['profile']=='rk3576-omarchy-desktop-20261210'
assert (root/'usr/bin/omarchy-install-ai-cli').exists(),'omarchy package is missing'
snippet=(Path(__file__).resolve().parent/'command-not-found.bash').read_text()
target=root/'usr/local/lib/omarchy/command-not-found.bash'
target.parent.mkdir(parents=True,exist_ok=True)
target.write_text(snippet);target.chmod(0o644)
bashrc=root/'etc/bash.bashrc'
text=bashrc.read_text()
begin='# BEGIN recomputer command-not-found autoload'
end='# END recomputer command-not-found autoload'
block=(begin+'\n'
 '[[ -r /usr/local/lib/omarchy/command-not-found.bash ]] && '
 'source /usr/local/lib/omarchy/command-not-found.bash\n'
 +end+'\n')
if begin in text:
  head,rest=text.split(begin,1)
  tail=rest.split(end,1)[1].lstrip('\n') if end in rest else ''
  text=head+block+(tail and tail+'\n' if tail else '')
else:
  text=text.rstrip('\n')+'\n\n'+block
bashrc.write_text(text)
profile['command_not_found_ai_cli_autoload']={
 'shell':'bash','bashrc':'/etc/bash.bashrc',
 'installer':'omarchy-install-ai-cli','agents':'omarchy curated AI CLIs'}
profile_path.write_text(json.dumps(profile,indent=2)+'\n')
print('COMMAND_NOT_FOUND_AUTOLOAD_INSTALLED',str(root))