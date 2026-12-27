#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
A=${XDG_CONFIG_HOME:-$HOME/.config}/hypr/config/autostart.lua
if grep -q galaxybook6/shell "$A" 2>/dev/null; then sed -i 's#"/usr/local/lib/galaxybook6/shell || noctalia"#"noctalia"#' "$A"; note "autostart.lua starts Noctalia directly again"; fi
rm -rf "$USER_BACKUP"
hypr_block remove crash-lock
for f in /usr/local/bin/Hyprland /usr/local/lib/galaxybook6/relock /usr/local/lib/galaxybook6/shell; do sys_take $f; done
sudo rmdir /usr/local/lib/galaxybook6 2>/dev/null || :
say "Done. It takes effect from the next login."
