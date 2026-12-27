#!/bin/bash
# Fingerprint reader: ./install.sh [-y] [--sudo]
#   --sudo   also ask for a finger in sudo (only while the lid is open; the password always works)
. "$(dirname "$0")/../lib/common.sh"
check_model
build_install libfprint-egismoc-sdcp
pacman -Qq fprintd >/dev/null 2>&1 || sudo pacman -S --needed --noconfirm fprintd
sys_put "$PART_DIR/files/galaxybook6-fprintd" /usr/lib/systemd/system-sleep/galaxybook6-fprintd 755
if has_opt --sudo; then
    if grep -q pam_fprintd /etc/pam.d/sudo; then
        note "/etc/pam.d/sudo already asks for a finger, left as it is"
    else
        sys_put "$PART_DIR/files/galaxybook6-lid-open" /usr/local/libexec/galaxybook6-lid-open 755
        new=$(mktemp)
        awk '!done && $1 == "auth" { print "auth\t\t[success=ignore default=1]\tpam_exec.so quiet /usr/local/libexec/galaxybook6-lid-open"
                                     print "auth\t\tsufficient\tpam_fprintd.so max-tries=2 timeout=10"; done = 1 } { print }' /etc/pam.d/sudo > "$new"
        [ "$(grep -c pam_fprintd "$new")" = 1 ] || { rm -f "$new"; die "/etc/pam.d/sudo looks unusual, not changed"; }
        sys_put "$new" /etc/pam.d/sudo 644; rm -f "$new"
    fi
fi
say "Done. Enrol a finger with: fprintd-enroll"
