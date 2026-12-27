#!/bin/bash
# Windows-like autoscroll with the mouse wheel: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
pacman -Qq galaxybook6-ui >/dev/null 2>&1 || build_install ../galaxy-book-menu/galaxybook6-ui
build_install galaxybook6-autoscroll
sudo udevadm control --reload; sudo udevadm trigger --subsystem-match=input --subsystem-match=misc --action=change
systemctl --user daemon-reload || :
systemctl --user enable galaxybook6-autoscroll.service
systemctl --user restart galaxybook6-autoscroll.service || note "it will start at the next login"
say "Done. Hold the wheel and move the mouse. Settings: ~/.config/galaxybook6-autoscroll/settings.toml"
