#!/bin/bash
# Noctalia with our patches in place of the package noctalia: ./install.sh [-y]   (10-15 minutes of building)
. "$(dirname "$0")/../lib/common.sh"
ours=$(sed -n 's/^pkgver=//p' "$PART_DIR/noctalia-galaxybook6/PKGBUILD")
repo=$(LC_ALL=C pacman -Si noctalia 2>/dev/null | awk '/^Version/ {sub(/-.*/, "", $3); print $3; exit}')
if [ -n "$repo" ] && [ "$(vercmp "$repo" "$ours")" -gt 0 ]; then
    note "The repositories already have Noctalia $repo, these patches are for $ours."
    confirm "Install the older, patched $ours?" || die "stopped, nothing was changed"
fi
build_install noctalia-galaxybook6
sudo systemctl start galaxybook6-power.socket || note "the energy counter starts after a restart, until then the Power tab shows only the battery"
say "Done. Restart Noctalia or log in again."
note "Going back: ./uninstall.sh. New Noctalia versions: ./rebuild.sh"
