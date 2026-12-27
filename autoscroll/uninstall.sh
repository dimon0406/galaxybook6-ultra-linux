#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
systemctl --user disable --now galaxybook6-autoscroll.service 2>/dev/null || :
systemctl --user stop galaxybook6-autoscroll-engine.service galaxybook6-autoscroll-overlay.service 2>/dev/null || :
remove_pkgs galaxybook6-autoscroll
pacman -Qq galaxybook6-tray >/dev/null 2>&1 || remove_pkgs galaxybook6-ui            # the menu uses it too
note "Your settings stay in ~/.config/galaxybook6-autoscroll."
say "Done."
