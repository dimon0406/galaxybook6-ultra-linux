#!/bin/bash
# The Galaxy Book menu in the system tray: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
build_install galaxybook6-ui; build_install galaxybook6-tray
if [ -f "${XDG_CONFIG_HOME:-$HOME/.config}/hypr/hyprland.lua" ]; then
    hypr_block add galaxy-book-menu || note "VRR cannot be switched from the menu, the rest works"
fi
say "Done. It starts at the next login, or now with: galaxybook6-tray &"
