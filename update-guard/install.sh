#!/bin/bash
# Updates leave the packages of this repository alone: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
sys_put "$PART_DIR/files/galaxybook6-own.conf" /etc/pacman.d/galaxybook6-own.conf 644
sys_put "$PART_DIR/files/galaxybook6-own" /usr/local/bin/galaxybook6-own 755
sudo bash "$PART_DIR/files/pacman-include" add
say "Done. What has come out for them: galaxybook6-own news"
