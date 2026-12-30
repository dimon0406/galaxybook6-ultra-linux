# Galaxy Book menu

A tray menu for the settings of the laptop. Works in Hyprland with Noctalia and in Plasma. English, or Russian if the system is.

* **Automatic brightness** of the laptop screen by the light sensor, with your correction remembered. What changed it, and when, is
  in `~/.local/state/galaxybook6-tray/correction.log`. External monitors are not touched.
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
says why. For now: `charge-limit`. The Power tab of the patched [Noctalia](../noctalia) uses it.

## More settings

Two keyboard layouts (optional): `"layout_internal": "us", "layout_external": "gb"` in that file switches the first layout
while a USB keyboard is connected. `"layout_ignore": ["1234:abcd"]` lists USB ids that are not a real keyboard.

`igpu-run PROGRAM`, installed with it, starts a program on the Intel graphics only, so that the NVIDIA card keeps sleeping.
