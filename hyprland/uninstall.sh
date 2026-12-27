#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
C=${XDG_CONFIG_HOME:-$HOME/.config}
hypr_block remove hyprland
for f in "$PART_DIR"/files/*; do user_take "$C/hypr/galaxybook6/${f##*/}"; done
user_take "$C/noctalia/zzz-galaxybook6.toml"; user_take "$C/noctalia/galaxybook6-keys.conf"
note "Your own local.lua stays in $C/hypr/galaxybook6."
gsettings reset org.gnome.desktop.wm.preferences button-layout 2>/dev/null || :
say "Done. Log out and in again."
