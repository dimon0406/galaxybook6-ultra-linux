#!/bin/bash
# The microphone light on Fn+F10: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
check_model
for k in $(for k in /usr/lib/modules/*/pkgbase; do cat "$k" 2>/dev/null; done | sort -u); do
    pacman -Qq "$k-headers" >/dev/null 2>&1 || { say "Installing $k-headers (needed to build the module)"; sudo pacman -S --needed --noconfirm "$k-headers"; }
done
build_install galaxybook6-micled-dkms
say "Done. Restart the computer. The light is driven by the package from the folder fn-keys."
