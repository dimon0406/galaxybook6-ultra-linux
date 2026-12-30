#!/bin/bash
# The Galaxy Book menu in the system tray and the settings window: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
build_install galaxybook6-ui; build_install galaxybook6-tray; build_install galaxybook6-settings
if [ -f "${XDG_CONFIG_HOME:-$HOME/.config}/hypr/hyprland.lua" ]; then
    hypr_block add galaxy-book-menu || note "VRR cannot be switched from the menu, the rest works"
fi
if pkill -u "$(id -u)" -f 'python3?.* /usr/bin/galaxybook6-tray'; then        # an older version is running
    sleep 1; setsid galaxybook6-tray >/dev/null 2>&1 &
fi
say "Done. The menu starts at the next login, or when you open Galaxy Book Settings."
