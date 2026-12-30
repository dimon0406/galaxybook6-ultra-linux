#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
sudo systemctl stop galaxybook6-power.socket 2>/dev/null || :
swap_back noctalia-galaxybook6 noctalia
say "Done. Restart Noctalia or log in again."
