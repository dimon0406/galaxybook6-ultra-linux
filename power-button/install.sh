#!/bin/bash
# Power button: a short press does not shut down any more: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
sys_put "$PART_DIR/files/50-galaxybook6-power-key.conf" /etc/systemd/logind.conf.d/50-galaxybook6-power-key.conf 644
sudo systemctl reload systemd-logind
say "Done. A short press does nothing, holding the button for 5 seconds shuts down."
