#!/bin/bash
# Ambient light sensor: ./install.sh [-y] /path/to/BASW-A3934A1A_1063.ZIP
. "$(dirname "$0")/../lib/common.sh"
Z=BASW-A3934A1A_1063.ZIP
zip=${OPTS[0]:-$PART_DIR/$Z}
[ -f "$zip" ] || die "give the path to $Z, the driver archive you downloaded from Samsung (see light-sensor/README.md)"
echo "687076f1c7f6916fae3fa0b4c2ce8a6174a13146df43ff58c70e27f8c61d7838  $zip" | sha256sum -c --quiet || die "this is not the driver version that was tested, stopped"
case $MODEL in *"Galaxy Book6 Ultra"*) ;; *) die "this firmware is for the Galaxy Book6 Ultra, but this computer is \"$MODEL\"" ;; esac
[ "$zip" -ef "$PART_DIR/galaxybook6-ish-firmware/$Z" ] || cp "$zip" "$PART_DIR/galaxybook6-ish-firmware/$Z"
build_install galaxybook6-ish-firmware
pacman -Qq iio-sensor-proxy >/dev/null 2>&1 || sudo pacman -S --needed --noconfirm iio-sensor-proxy
say "Done. Restart the computer. To check: monitor-sensor --light"
