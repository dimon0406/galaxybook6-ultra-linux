#!/bin/bash
# Built-in camera: ./install.sh [-y] [--no-virtual-camera] [--white-balance]
. "$(dirname "$0")/../lib/common.sh"
check_model
if has_opt --white-balance && [ ! -f "$PART_DIR/galaxybook6-libcamera-awb/sc200pc.yaml" ]; then
    die "--white-balance needs the calibration first, see \"Factory colours\" in camera/README.md"
fi
kernels=$(for k in /usr/lib/modules/*/pkgbase; do cat "$k" 2>/dev/null; done | sort -u)
for k in $kernels; do pacman -Qq "$k-headers" >/dev/null 2>&1 || { say "Installing $k-headers (needed to build the modules)"; sudo pacman -S --needed --noconfirm "$k-headers"; }; done
build_install galaxybook6-camera-dkms
if ! has_opt --no-virtual-camera; then
    pacman -Qq v4l2-relayd >/dev/null 2>&1 || build_install v4l2-relayd
    build_install galaxybook6-vcam
    systemctl --user daemon-reload || :
    systemctl --user enable galaxybook6-vcam.service
fi
! has_opt --white-balance || build_install galaxybook6-libcamera-awb
say "Done. Restart the computer. Secure Boot users: see \"Secure Boot\" in the main README."
