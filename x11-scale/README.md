# Scale for X11 programs

Programs without Wayland (Steam, Zoom and others) were tiny on the laptop screen or did not follow the scale after a dock was
plugged in. This small service tells them the scale of the screen. Games keep the real resolution.

```sh
./install.sh
./uninstall.sh
```

CachyOS sets `xwayland.force_zero_scaling = true` in Hyprland: X11 programs get the real pixels, which games need, and have to do
the scaling themselves. Nobody told them how much. The service puts the scale into `Xft.dpi` and into XSETTINGS (`Xft/DPI`), which Steam, Qt,
Chromium, Electron and GTK read. Wine and Proton read neither. It listens to Hyprland, so it does nothing between changes; no window
and no Hyprland setting is touched. In Plasma it exits at once, Plasma does this itself.

## What to know

* **X11 has one scale for all screens.** The service takes the one of the laptop screen when it is alone, and the one of the external screens when
  there are any. With a laptop screen at 167% next to a monitor at 107%, an X11 window on the laptop screen is too small. This cannot be solved from outside;
  use the Wayland version of a program if there is one.
* Steam changes its size at once. Most others look only when they start: a notification names the ones to restart.
* **Checked** on the laptop screen of a Galaxy Book6 Ultra. The change of the scale with a dock and external monitors was checked in a virtual
  machine only.
* `galaxybook6-xscale --print` shows the scale it would use.

The rule for the preview of Zoom in [hyprland](../hyprland) works with and without this service.
