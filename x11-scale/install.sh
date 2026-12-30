#!/bin/bash
# X11 programs follow the scale of the screen in Hyprland: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
build_install galaxybook6-xscale
C=${XDG_CONFIG_HOME:-$HOME/.config}/hypr
grep -rqsE 'force_zero_scaling *= *true' "$C" || note "Set xwayland = { force_zero_scaling = true } in your Hyprland config, otherwise X11 programs are scaled twice."
systemctl --user daemon-reload 2>/dev/null || :
if [ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ]; then systemctl --user restart galaxybook6-xscale.service || note "it did not start now, it will at the next login"; fi
say "Done. Restart the X11 programs that are open (Steam, Zoom)."
