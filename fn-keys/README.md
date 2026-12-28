# Fn keys

| Key | What it does |
|---|---|
| Fn+F4 | screens: extend, mirror, external only, laptop only. Not in this folder, see [monitors](../monitors) |
| Fn+F5 | touchpad off and on. It stays off after sleep, without the haptic click; after a restart it is on |
| Fn+F10 | microphone off and on |
| Fn+F11 | built-in camera off and on. Programs that are using it see black; nobody but root can open it while it is off |

```sh
./install.sh
./uninstall.sh
```

Log out and in afterwards.

Fn+F10 and Fn+F11 work in any desktop. Fn+F5 arrives as the key F24 and needs a shortcut:

* Hyprland: included in the folder [hyprland](../hyprland), or by hand:
  `hl.bind("code:202", hl.dsp.exec_cmd("galaxybook6-fnkey touchpad toggle"), { ignore_mods = true, locked = true })`
* other desktops: bind F24 to `galaxybook6-fnkey touchpad toggle`.

The command also works by hand: `galaxybook6-fnkey mic|cam|touchpad on|off|toggle`.

No password is asked for the camera and the touchpad, but only in the active session at the computer (polkit).
