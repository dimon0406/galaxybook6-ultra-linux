# Monitors: Monique, Super+P and Fn+F4

[Monique](https://github.com/ToRvaLDz/monique) by Marco Migozzi is a graphical monitor configurator: drag the screens, save the
layout as a profile, and its daemon applies the profile whose monitors are connected. Here it is with a patch, plus a
menu of screen modes for Super+P and Fn+F4. Needs Hyprland 0.55 or later with the Lua config of CachyOS.

```sh
./install.sh
./uninstall.sh
```

Log out and in afterwards. An installed original `monique` is replaced; your profiles are kept.

## Super+P and Fn+F4

A menu as in Windows: laptop only, mirror, extend, external only. The key again goes to the next line; or use the arrows, 1–4 or the
mouse. Enter applies, Esc closes. Fn+F4 sends Super+P, so both do the same, and the colour picker of CachyOS moves to
**Super+Shift+P**.

* "Extend" brings back the layout you saved for these monitors.
* Unplug the monitor in "external only" and the laptop screen comes on by itself.
* No second screen, or the lid is closed: the note says so and nothing changes.
* After sleep and at login the saved profile is applied, not the last mode from the menu.

## What the patch changes in Monique

The patch is for version 1.1.1. It runs on the laptop; docking, undocking, the lid and sleep
were checked with virtual monitors only, a real dock and external monitors not yet.
One test of the project, `test_pinned_profile_survives_the_standby_flap_it_causes`, fails with the patch, as it did with 1.1.0: the daemon applies
the same profile once more.

* A monitor you plug in shows up in the open window at once. Before, a new monitor (a TV, AR glasses) could be missing even
  after a restart of Monique: a profile without it was loaded because half of the monitors matched.
* "Keep Settings" and "Save" remember a new monitor by its name, whatever port it is on. Save also applies the layout.
* Scales: Hyprland takes only those that give a whole number of points and silently replaces others (1920x1080: 1.1 becomes
  1.2). Monique now picks the nearest valid one itself and tells you, so the positions fit.
* Monitors always share an edge. Hyprland puts a new one at the top (y = 0), where it may touch the others only at a corner and
  the pointer cannot cross. A layout that already touches is not changed.
* Apply compares the result with Hyprland and writes `~/.local/state/monique.log`.
* 10-bit colour and exact scales (1.0666667) are no longer lost on Apply.
* No layout changes while the computer goes to sleep or wakes up: that crashed Hyprland 0.57.2.

The package leaves out Monique's polkit rule, so it does not copy the layout to the SDDM login screen.

Monique is under the GPL-3.0-or-later, and so are the patch and `display-switch`, which uses its modules, and `display-menu`.
