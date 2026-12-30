#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
sudo bash "$PART_DIR/files/pacman-include" remove          # first the line, then the file it names
sys_take /etc/pacman.d/galaxybook6-own.conf
sys_take /usr/local/bin/galaxybook6-own
say "Done. From now on an update may replace the packages of this repository."
