#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
pkill -u "$(id -u)" -f 'python3?.* /usr/bin/galaxybook6-settings' || :
pkill -u "$(id -u)" -f 'python3?.* /usr/bin/galaxybook6-tray' || :
[ ! -f "${XDG_CONFIG_HOME:-$HOME/.config}/hypr/hyprland.lua" ] || hypr_block remove galaxy-book-menu
remove_pkgs galaxybook6-settings galaxybook6-tray
pacman -Qq galaxybook6-autoscroll >/dev/null 2>&1 || remove_pkgs galaxybook6-ui      # autoscroll uses it too
note "Your settings stay in ~/.config/galaxybook6-tray.json and ~/.config/galaxybook6-settings.json, the logs in ~/.local/state/galaxybook6-tray."
say "Done."
