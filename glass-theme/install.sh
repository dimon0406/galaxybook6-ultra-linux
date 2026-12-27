#!/bin/bash
# Glass: look, palettes and wallpapers for Hyprland and Noctalia: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
need_hypr
C=${XDG_CONFIG_HOME:-$HOME/.config}
user_put "$PART_DIR/glass.lua" "$C/hypr/config/glass.lua"
user_put "$PART_DIR/zz-glass.toml" "$C/noctalia/zz-glass.toml"
for f in "$PART_DIR"/palettes/*.json; do user_put "$f" "$C/noctalia/palettes/${f##*/}"; done
for f in "$PART_DIR"/wallpapers/*.jpg; do user_put "$f" "$HOME/Pictures/Glass/${f##*/}"; done
user_put "$PART_DIR/fonts/Onest-Variable.ttf" "$HOME/.local/share/fonts/glass/Onest-Variable.ttf"
command -v fc-cache >/dev/null && fc-cache "$HOME/.local/share/fonts" || :
if [ -f "$C/kitty/kitty.conf" ]; then
    user_put "$PART_DIR/kitty-glass.conf" "$C/kitty/glass.conf"
    grep -qx 'include glass.conf' "$C/kitty/kitty.conf" || printf '\ninclude glass.conf\n' >> "$C/kitty/kitty.conf"
fi
hypr_block add glass-theme
say "Done. Log out and in again. Super+Shift+W changes the wallpaper, the colours follow."
