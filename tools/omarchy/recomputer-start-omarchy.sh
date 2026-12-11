#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
 echo 'Log in as your own account on the HDMI console before starting Omarchy.' >&2; exit 1
fi
if [[ -n ${SSH_CONNECTION:-} || -n ${SSH_TTY:-} ]]; then
 echo 'Start this session locally on the HDMI console, not through SSH.' >&2; exit 1
fi
case $(tty 2>/dev/null || true) in /dev/tty[1-9]|/dev/tty[1-9][0-9]) ;; *)
 echo 'A local Linux virtual terminal is required.' >&2; exit 1 ;; esac
test -f "$HOME/.local/state/recomputer/omarchy-user-ready" || {
 echo 'User setup is incomplete. Run recomputer-omarchy-user-setup as your account.' >&2; exit 1;
}
if grep -Eq '(^| )module_blacklist=[^ ]*panfrost' /proc/cmdline; then
 echo 'GPU validation is pending: the current boot intentionally blocks Panfrost.' >&2
 echo 'Keep the safe console until the controlled RK3576 GPU test is complete.' >&2; exit 1
fi
test -d /sys/module/panfrost && compgen -G '/dev/dri/renderD*' >/dev/null || {
 echo 'The Panfrost module and a DRM render node are required before starting this session.' >&2; exit 1;
}
export OMARCHY_PATH=/usr/share/omarchy
exec uwsm start -g -1 -e -D Hyprland hyprland.desktop
