#!/bin/bash
# After a crash of Hyprland: your own config again, locked, with a password: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
need_hypr
command -v noctalia >/dev/null || die "this part needs Noctalia (it shows the password window)"
for f in relock shell; do sys_put "$PART_DIR/files/$f" /usr/local/lib/galaxybook6/$f 755; done
sys_put "$PART_DIR/files/Hyprland" /usr/local/bin/Hyprland 755
hypr_block add crash-lock
A=${XDG_CONFIG_HOME:-$HOME/.config}/hypr/config/autostart.lua
if grep -q '^[^-]*hl.exec_cmd("noctalia")' "$A" 2>/dev/null; then
    new=$(mktemp); sed 's#^\([^-]*\)hl.exec_cmd("noctalia")#\1hl.exec_cmd("/usr/local/lib/galaxybook6/shell || noctalia")#' "$A" > "$new"; user_put "$new" "$A"; rm -f "$new"
elif ! grep -q galaxybook6/shell "$A" 2>/dev/null; then
    note "Could not find the line that starts Noctalia. Replace it yourself in your autostart with:"
    note '  hl.exec_cmd("/usr/local/lib/galaxybook6/shell || noctalia")'
fi
say "Done. It works from the next login."
