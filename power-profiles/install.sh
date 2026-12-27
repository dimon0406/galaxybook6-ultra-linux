#!/bin/bash
# Power profiles that set everything: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
check_model
build_install galaxybook6-power-profiles
say "Done. The chosen profile was not changed: $(powerprofilesctl get 2>/dev/null || echo '(the service is not running)')"
