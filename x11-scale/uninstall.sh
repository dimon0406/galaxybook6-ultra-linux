#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
systemctl --user stop galaxybook6-xscale.service 2>/dev/null || :
remove_pkgs galaxybook6-xscale
systemctl --user daemon-reload 2>/dev/null || :
say "Done. Restart the X11 programs that are open."
