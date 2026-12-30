#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
C=${XDG_CONFIG_HOME:-$HOME/.config}
hypr_block remove monitors
for f in display.lua display-switch display-menu; do user_take "$C/hypr/galaxybook6/$f"; done
pkill -u "$(id -u)" -x moniqued || :
remove_pkgs monique-galaxybook6
note "Your profiles stay in $C/monique, the last layout in $C/hypr/monitors.lua."
say "Done. Log out and in again."
