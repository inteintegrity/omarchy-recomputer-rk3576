from pathlib import Path
import json,hashlib,subprocess
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-integrated'
WORK=Path('/var/tmp/recomputer-omarchy-integrated-20261209')
ROOT=WORK/'rootfs'
assert (WORK/'task-id').read_text().strip()=='recomputer-omarchy-integrated-20261209'
source=json.loads((OUT/'source-manifest.json').read_text())
for row in source['downloads']:
 assert hashlib.file_digest((OUT/'sources'/row['name']).open('rb'),'sha256').hexdigest()==row['sha256']
conf=(BASE/'artifacts/2026-12-08-omarchy-research/migration-plan/source-cache/pacman-arm-stable.txt').read_text()
# Explicit target arch: qemu uname must never select the build host's repositories.
conf=conf.replace('Architecture = auto','Architecture = aarch64')
conf=conf.replace('Include = /etc/pacman.d/mirrorlist','Server = https://arm-stable-mirror.omarchy.org/$arch/$repo')
conf=conf.replace('DownloadUser = alpm','')
# Freeze paired kernel updates until a board-tested boot/recovery workflow exists.
conf=conf.replace('[options]','[options]\nIgnorePkg = linux-recomputer-rk3576-vendor firmware-recomputer-rk3576-vendor')
(ROOT/'etc/pacman.conf').write_bytes(conf.encode())
subprocess.run(['bash',str(BASE/'tools/omarchy/run_integrated_guest.sh'),'plan'],check=True)
