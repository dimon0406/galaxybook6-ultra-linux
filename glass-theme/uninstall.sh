#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
C=${XDG_CONFIG_HOME:-$HOME/.config}
hypr_block remove glass-theme
[ ! -f "$C/kitty/kitty.conf" ] || python3 - "$C/kitty/kitty.conf" <<'P'
import sys
s = open(sys.argv[1]).read()
open(sys.argv[1], 'w').write(s.replace('\ninclude glass.conf\n', ''))
P
user_take "$C/hypr/config/glass.lua"; user_take "$C/noctalia/zz-glass.toml"; [ ! -e "$C/kitty/glass.conf" ] || user_take "$C/kitty/glass.conf"
for f in "$PART_DIR"/palettes/*.json; do user_take "$C/noctalia/palettes/${f##*/}"; done
for f in "$PART_DIR"/wallpapers/*.jpg; do user_take "$HOME/Pictures/Glass/${f##*/}"; done
user_take "$HOME/.local/share/fonts/glass/Onest-Variable.ttf"
rmdir "$HOME/Pictures/Glass" "$HOME/.local/share/fonts/glass" 2>/dev/null || :
say "Done. Log out and in again. If the wallpaper is gone, pick another one with Super+Shift+W."
