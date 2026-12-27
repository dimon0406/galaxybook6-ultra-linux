#!/bin/bash
. "$(dirname "$0")/../lib/common.sh"
systemctl --user disable --now galaxybook6-vcam.service 2>/dev/null || :
remove_pkgs galaxybook6-libcamera-awb galaxybook6-vcam v4l2-relayd galaxybook6-camera-dkms
say "Done. Restart the computer."
