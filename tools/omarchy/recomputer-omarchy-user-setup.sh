#!/usr/bin/env bash
# Runs after useradd has copied the package-owned /etc/skel; never as root.
set -euo pipefail
test "$(id -u)" -ge 1000
export OMARCHY_PATH=/usr/share/omarchy
export OMARCHY_INSTALL=$OMARCHY_PATH/install
export OMARCHY_SETUP_CONTEXT=provision-owner
export OMARCHY_USER_NAME=${USER:?}
export OMARCHY_USER_EMAIL=''
export PATH=/usr/local/bin:/usr/bin:/bin
export XDG_CONFIG_HOME="$HOME/.config" XDG_STATE_HOME="$HOME/.local/state"
test -s "$HOME/.config/hypr/hyprland.lua"
omarchy-provision-user --first-install
# Keep optional uninstalled app shortcuts out of the initial binding set.
config=$HOME/.config/hypr/hyprland.lua
if ! grep -q '^omarchy_preinstalled_bindings = false' "$config"; then
 sed -i '/^-- Load Omarchy defaults\./i omarchy_preinstalled_bindings = false' "$config"
fi
test -s "$HOME/.local/state/omarchy/current/theme.name"
test -s "$HOME/.local/state/omarchy/current/theme/hyprland.lua"
test -s "$HOME/.local/state/omarchy/current/theme/foot.ini"
mkdir -p "$HOME/.local/state/recomputer"
touch "$HOME/.local/state/recomputer/omarchy-user-ready"
echo 'RK3576 Omarchy user defaults initialized.'
