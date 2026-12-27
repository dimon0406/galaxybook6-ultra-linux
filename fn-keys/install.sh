#!/bin/bash
# Fn+F5 touchpad, Fn+F10 microphone, Fn+F11 camera: ./install.sh [-y]
. "$(dirname "$0")/../lib/common.sh"
check_model
build_install galaxybook6-fnkeys
say "Done. Log out and in again."
note "Fn+F5 also needs a shortcut in your desktop: the folder hyprland has it, for others see fn-keys/README.md."
