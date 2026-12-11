"""Enable the validated AIC8800D80 UART4 H4 Bluetooth transport."""
from pathlib import Path
import argparse,json,os,subprocess
p=argparse.ArgumentParser();p.add_argument('--root',required=True);a=p.parse_args()
root=Path(a.root).resolve()
assert os.name=='posix' and os.geteuid()==0
assert root==Path('/') or root==Path('/var/tmp/recomputer-omarchy-live-20261210/rootfs')
profile_path=root/'etc/recomputer-omarchy.json';profile=json.loads(profile_path.read_text())
assert profile['profile']=='rk3576-omarchy-desktop-20261210'
assert (root/'usr/bin/btattach').exists()
helper=root/'usr/local/libexec/recomputer-wait-wireless';helper.parent.mkdir(parents=True,exist_ok=True)
helper.write_text('''#!/usr/bin/env bash
set -euo pipefail
case "$1" in
 wifi) target=/sys/class/net/wlan0; attempts=30 ;;
 hci) target=/sys/class/bluetooth/hci0; attempts=8 ;;
 *) exit 2 ;;
esac
for ((attempt=0;attempt<attempts;attempt++)); do
 test ! -e "$target" || exit 0
 sleep 1
done
echo "Timed out waiting for $target" >&2
exit 1
''');helper.chmod(0o755)
unit=root/'etc/systemd/system/recomputer-bluetooth-uart.service'
unit.write_text('''[Unit]
Description=Attach RK3576 AIC Bluetooth on UART4
After=NetworkManager.service systemd-udevd.service
Before=bluetooth.service
Wants=bluetooth.service
ConditionPathExists=/dev/ttyS4
[Service]
Type=simple
ExecStartPre=/usr/local/libexec/recomputer-wait-wireless wifi
ExecStartPre=/usr/bin/modprobe hci_uart
ExecStartPre=/usr/bin/rfkill unblock bluetooth
ExecStart=/usr/bin/btattach -B /dev/ttyS4 -S 1500000 -P h4
ExecStartPost=/usr/local/libexec/recomputer-wait-wireless hci
Restart=on-failure
RestartSec=5
TimeoutStartSec=45
[Install]
WantedBy=multi-user.target
''')
profile['bluetooth_uart']={'device':'/dev/ttyS4','speed':1500000,'protocol':'h4','firmware_loaded_by':'AIC SDIO BSP'}
profile_path.write_text(json.dumps(profile,indent=2)+'\n')
if root==Path('/'):
 subprocess.run(['systemctl','daemon-reload'],check=True)
 subprocess.run(['systemctl','enable','--now','recomputer-bluetooth-uart.service'],check=True)
else:
 subprocess.run(['systemctl','--root',str(root),'enable','recomputer-bluetooth-uart.service'],check=True)
 subprocess.run(['systemd-analyze','--man=no','--root='+str(root),'verify','recomputer-bluetooth-uart.service'],check=True)
print('VALIDATED_AIC_BLUETOOTH_UART_CONFIGURED',str(root))

