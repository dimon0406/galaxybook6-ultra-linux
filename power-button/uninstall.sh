#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
sys_take /etc/systemd/logind.conf.d/50-galaxybook6-power-key.conf
sudo systemctl reload systemd-logind
say "Done. The power button works as before."
