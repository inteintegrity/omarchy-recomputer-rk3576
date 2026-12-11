from pathlib import Path
import json
root=Path('/var/tmp/recomputer-omarchy-20261209/rootfs')
for file in [root/'etc/ssh/sshd_config',*sorted((root/'etc/ssh/sshd_config.d').glob('*'))]:
    print('FILE',str(file.relative_to(root)),'RESOLVED',str(file.resolve()))
    assert file.resolve().is_relative_to(root)
    if file.is_file():
        for line in file.read_text().splitlines():
            if line.startswith(('Include','PermitRootLogin','PasswordAuthentication','AllowUsers','AllowGroups','Match')):print(line)
