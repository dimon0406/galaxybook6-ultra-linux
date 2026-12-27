#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
remove_pkgs galaxybook6-ish-firmware
rm -f "$PART_DIR/galaxybook6-ish-firmware/BASW-A3934A1A_1063.ZIP"
say "Done. After a restart the kernel uses its generic sensor firmware again."
