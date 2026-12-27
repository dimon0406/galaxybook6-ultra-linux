#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
if [ -e /usr/local/libexec/galaxybook6-lid-open ]; then       # first the lines in sudo, then the file they call
    new=$(mktemp)
    awk '/galaxybook6-lid-open/ { getline; next } { print }' /etc/pam.d/sudo > "$new"
    sudo install -m644 "$new" /etc/pam.d/sudo; rm -f "$new"; sudo rm -f "$SYS_BACKUP/etc/pam.d/sudo"
    sys_take /usr/local/libexec/galaxybook6-lid-open
fi
sys_take /usr/lib/systemd/system-sleep/galaxybook6-fprintd
swap_back libfprint-egismoc-sdcp-git libfprint
say "Done. The stored fingerprints were not touched."
