#!/bin/bash
# Monique with our changes and the Fn+F4 screen switch: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
need_hypr
C=${XDG_CONFIG_HOME:-$HOME/.config}
build_install monique-galaxybook6
if [ ! -e "$C/monique/settings.json" ]; then       # Lua config only; close the lid with a monitor connected: laptop screen off
    mkdir -p "$C/monique"
    printf '{\n  "hypr_config_format": "lua",\n  "clamshell_mode": true,\n  "update_sddm": false,\n  "update_greetd": false\n}\n' > "$C/monique/settings.json"
fi
for f in display.lua display-switch; do user_put "$PART_DIR/files/$f" "$C/hypr/galaxybook6/$f"; done
chmod 755 "$C/hypr/galaxybook6/display-switch"
hypr_block add monitors
say "Done. Log out and in again, then open Monique and save your layout."
