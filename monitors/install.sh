#!/bin/bash
# Monique with our changes and the menu of screen modes for Super+P and Fn+F4: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
need_hypr
C=${XDG_CONFIG_HOME:-$HOME/.config}
pacman -Qq galaxybook6-ui >/dev/null 2>&1 || build_install ../galaxy-book-menu/galaxybook6-ui     # the look of the menu
build_install monique-galaxybook6
if [ ! -e "$C/monique/settings.json" ]; then       # Lua config only; close the lid with a monitor connected: laptop screen off
    mkdir -p "$C/monique"
    printf '{\n  "hypr_config_format": "lua",\n  "clamshell_mode": true,\n  "update_sddm": false,\n  "update_greetd": false\n}\n' > "$C/monique/settings.json"
fi
for f in display.lua display-switch display-menu; do user_put "$PART_DIR/files/$f" "$C/hypr/galaxybook6/$f"; done
chmod 755 "$C"/hypr/galaxybook6/display-{switch,menu}
hypr_block add monitors
say "Done. Log out and in again, then open Monique and save your layout."
