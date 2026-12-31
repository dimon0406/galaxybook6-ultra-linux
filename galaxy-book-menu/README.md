# Galaxy Book Settings and the tray menu

A window and a tray menu for the settings of the laptop. They work in Hyprland with Noctalia and in Plasma. English, or Russian if the system is.

![Display](../docs/screenshots/display.png)

* **Automatic brightness** of the laptop screen by the light sensor, with your correction remembered. What changed it, and when, is
  in `~/.local/state/galaxybook6-tray/correction.log`. External monitors are not touched.
  Dim the screen with the keys and switch automatic brightness off within 2 minutes: the correction from before the keys comes back.
* **Keyboard light** by the light sensor: a level for each kind of light, off after a pause in typing (**Turn off after**: 5 seconds
  to 5 minutes, your own time, or never). From the keyboard only the fact of a key press is taken, never which key.
* Fan mode and power profile, battery charge limit, USB charging while off, turning on with the lid.
* VRR: Always, Fullscreen apps only or Off (the default), and on which monitors. See [below](#vrr-in-hyprland).
* Screen rate, **Stay awake** with a timer, what keeps the laptop from sleeping.
* Autoscroll, camera, microphone, touchpad and power button, if the parts are installed.
* The NVIDIA card: is it asleep, and who can wake it. Looking does not wake it.

```sh
./install.sh
./uninstall.sh
```

Settings: `~/.config/galaxybook6-tray.json`. The [light sensor](../light-sensor) is needed for the automatic parts.

## The window

**Galaxy Book Settings** in the launcher, or a right click on the icon (Hyprland with the patched [Noctalia](../noctalia); elsewhere it is the first line
of the menu). Pages: Display, Keyboard, Power, Sleep & Lid, Touchpad & Mouse, Camera & Mic, System.

* The brightness curve with your correction, light thresholds and levels of the keyboard light, what goes from the charger into the laptop and the battery.
* **System**: did everything come back after sleep, and what was changed lately and where.
* Every page can go back to standard: you see first what would change, and there is an undo.
* Look: colours, light or dark, text size, density. The background goes from 20 to 100%, the cards have a slider of their own, text and buttons stay solid.
  The blur is the one of Hyprland, with a switch. 72% is the same as kitty in [glass-theme](../glass-theme).
* Ctrl+F searches, Ctrl+B folds the side panel, Ctrl+1…7 open the pages.
* Apart from its own look the window keeps no settings, and it does not run in the background. It asks the menu, which is started if it is not running.

Parts that are not installed (autoscroll, camera, Fn keys) are not shown.

| Sleep & Lid | The window itself |
|---|---|
| ![Sleep](../docs/screenshots/sleep.png) | ![App settings](../docs/screenshots/app.png) |

**Not checked yet** with real external monitors, only on the laptop screen and with virtual ones.

## VRR in Hyprland

The installer adds one line to `~/.config/hypr/hyprland.lua`, which loads `/usr/share/galaxybook6-tray/vrr.lua`. **VRR monitors**
lists the laptop screen and the external monitors that are connected; a monitor that is not ticked never gets VRR. The
choice stays after a config reload, a new login and a restart. While the menu is installed it decides: `vrr` in your own
monitor rules and `misc.vrr` have no effect.

Why a file of its own: Hyprland 0.57.2 does not notice a monitor rule in which only `vrr` has changed, so switching it off
with such a rule did nothing until the next config reload. With this file **Off** works at once, also under a full-screen window.

## Settings on D-Bus

The menu offers its settings on the session bus, so that other programs change the same thing and see each other's changes:
`org.galaxybook6.Tray`, `/org/galaxybook6/Settings`, interface `org.galaxybook6.Settings` with `Get(as) -> a{sv}`, `Set(s, v)` and
the signal `Changed(a{sv})`. `Set` answers after the value has been written and read back from the kernel, or with an error that
says why. Every setting of the menu is there, see the list in [service.py](galaxybook6-tray/service.py). The settings window and the Power tab of the
patched [Noctalia](../noctalia) use it, so the charge limit is the same one everywhere. If the menu is not running, the bus starts it.

## More settings

Two keyboard layouts (optional): `"layout_internal": "us", "layout_external": "gb"` in that file switches the first layout
while a USB keyboard is connected. `"layout_ignore": ["1234:abcd"]` lists USB ids that are not a real keyboard.

`igpu-run PROGRAM`, installed with it, starts a program on the Intel graphics only, so that the NVIDIA card keeps sleeping.
