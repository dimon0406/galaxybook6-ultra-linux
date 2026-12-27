#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
remove_pkgs galaxybook6-micled-dkms
say "Done. After a restart the stock samsung-galaxybook driver is used."
