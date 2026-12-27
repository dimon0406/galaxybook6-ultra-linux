#!/bin/bash
# Hyprland config on top of the CachyOS one: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
need_hypr
C=${XDG_CONFIG_HOME:-$HOME/.config}
for f in "$PART_DIR"/files/*; do user_put "$f" "$C/hypr/galaxybook6/${f##*/}"; done
chmod 755 "$C/hypr/galaxybook6/game-check"
[ -e "$C/hypr/galaxybook6/local.lua" ] || { cp "$PART_DIR/local.lua.example" "$C/hypr/galaxybook6/local.lua"; note "made $C/hypr/galaxybook6/local.lua: your monitors, keyboard and mouse go there"; }
user_put "$PART_DIR/noctalia.toml" "$C/noctalia/zzz-galaxybook6.toml"
user_put "$PART_DIR/galaxybook6-keys.conf" "$C/noctalia/galaxybook6-keys.conf"
if command -v noctalia >/dev/null && ! noctalia config validate >/dev/null 2>&1; then
    user_take "$C/noctalia/zzz-galaxybook6.toml"; note "this Noctalia did not accept our settings file, it was taken out again"
fi
hypr_block add hyprland
say "Done. Now edit $C/hypr/galaxybook6/local.lua, then log out and in again."
