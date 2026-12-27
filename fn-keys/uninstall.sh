#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
[ ! -x /usr/bin/galaxybook6-fnkey ] || [ ! -e /run/galaxybook6-touchpad-off ] || galaxybook6-fnkey touchpad on || :
systemctl --user stop galaxybook6-fnkeys.service galaxybook6-micled.service 2>/dev/null || :
remove_pkgs galaxybook6-fnkeys
say "Done. Log out and in again."
