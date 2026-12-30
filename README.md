# Samsung Galaxy Book6 Ultra on Linux

![Galaxy Book Settings: display](docs/screenshots/display.png)

| Power | Keyboard light |
|---|---|
| ![Power page](docs/screenshots/power.png) | ![Keyboard page](docs/screenshots/keyboard.png) |

The pictures are from a virtual machine, the numbers in them are made up.

Fixes and extras that make a Galaxy Book6 Ultra (Intel Panther Lake, NVIDIA RTX) pleasant to use with
**CachyOS, Hyprland and Noctalia**. Every part has its own folder with `install.sh` and `uninstall.sh`, so you can take
only what you need.

> **At your own risk.** This is a personal project with no warranty. The fixes run on one laptop, and these cleaned-up versions were tested in a virtual machine only ([details](#how-it-was-checked)). Some parts replace a
> system package, a kernel module, or the script that starts Hyprland when you log in and restarts it locked after a crash. Read the README of a part before installing it, keep a
> backup or a snapshot, and know how to reach a text console (Ctrl+Alt+F3).

> **Made with Claude Code.** The code, the patches and this text were written with [Claude Code](https://claude.com/claude-code)
> and tested by the owner of the laptop.

## Tested on

The laptop and versions the fixes were made for:

| | |
|---|---|
| Laptop | Galaxy Book6 Ultra, NP960UJH, 2880x1800 OLED, BIOS PAMC.2.6.52.444 |
| System | CachyOS, linux-cachyos 7.4.0. The kernel modules were also built for 7.3 and 6.18 LTS |
| Desktop | Hyprland 0.57.2 (Lua config), Noctalia 5.8.0, package cachyos-hypr-noctalia 1.2.6 |
| Camera | libcamera 0.7.2, PipeWire with WirePlumber |

Other Galaxy Book6 models: parts of it may work, nobody has checked. The installers of the hardware parts look at the
model and ask before going on.

## What is here

| Folder | What it does | Needs |
|---|---|---|
| [camera](camera) | The built-in camera works, also in Telegram, Discord, Zoom and Chrome | |
| [mic-led](mic-led) | The light on Fn+F10 shows that the microphone is off | fn-keys |
| [fn-keys](fn-keys) | Fn+F5 touchpad, Fn+F10 microphone, Fn+F11 camera. A touchpad that is off stays off after sleep | |
| [fingerprint](fingerprint) | The fingerprint reader works, also after sleep; `sudo` does not wait for a finger when the lid is closed | |
| [power-button](power-button) | A short press does not shut down any more (the fingerprint reader is in the button) | |
| [crash-lock](crash-lock) | If Hyprland or Noctalia crashes (dock, lid, sleep), the desktop comes back **locked** | Hyprland, Noctalia |
| [light-sensor](light-sensor) | The ambient light sensor works | a file from Samsung |
| [power-profiles](power-profiles) | performance, balanced and power-saver also set the CPU governor and the mode of the Samsung firmware, and keep it after sleep. Your choice survives a restart and a power cut. With [measurements](power-profiles#measured) | |
| [galaxy-book-menu](galaxy-book-menu) | **Galaxy Book Settings**, a window with everything in one place, and a tray menu: automatic brightness, keyboard light, power profile, charge limit, stay awake, screen rate, VRR per monitor, what keeps the NVIDIA card awake | |
| [autoscroll](autoscroll) | Hold the wheel and move the mouse to scroll, as in Windows. Pauses in games | |
| [noctalia](noctalia) | Patched Noctalia: workspace overview that follows the fingers, a tab with shortcuts and your own buttons, lock and lid fixes | |
| [hyprland](hyprland) | Hyprland config: gestures, 5 workspaces per monitor, windows that find their way back after undocking, hiding windows | cachyos-hypr-noctalia, best with noctalia |
| [monitors](monitors) | Monique, a graphical monitor configurator, with fixes for new monitors, scales and gaps; Super+P and Fn+F4 open a menu: laptop only, mirror, extend, external only | cachyos-hypr-noctalia |
| [x11-scale](x11-scale) | Programs without Wayland (Steam, Zoom) follow the scale of the screen, games keep the real resolution | Hyprland |
| [update-guard](update-guard) | Updates (pacman, paru, yay, Cachy-Update) do not replace the packages of this repository, and you see when a new version is out | |
| [glass-theme](glass-theme) | The Glass look: 6 palettes, 12 wallpapers, font | cachyos-hypr-noctalia |

**Sleep, lid and dock** have no folder of their own: the fixes are in `fingerprint` (reader after sleep), `fn-keys`
(touchpad after sleep), `noctalia` (locks before sleep at once), `galaxy-book-menu` (does not touch Hyprland while it wakes
up, which used to crash it), `crash-lock` and `hyprland` (windows and workspaces on a dock).

## Install

First get the repository and go into its folder:

```sh
git clone https://github.com/dimon0406/galaxybook6-ultra-linux
cd galaxybook6-ultra-linux
```

Each folder is installed separately. For example, the camera:

```sh
cd camera
./install.sh
cd ..
```

Want everything? Run this from the repository folder:

```sh
bash -c '
for part in camera fn-keys mic-led fingerprint power-button light-sensor power-profiles noctalia \
            galaxy-book-menu autoscroll glass-theme hyprland monitors x11-scale crash-lock update-guard; do
    echo "=== $part"
    (cd "$part" && ./install.sh) || { echo "Stopped at $part, the parts after it were not installed."; exit 1; }
done
echo "Everything is installed. Restart the computer."
'
```

It installs the parts in the right order, stops at the first error, and works in bash, zsh and fish. Before you start:
`light-sensor` needs a file from Samsung. Download it as described in [light-sensor](light-sensor) and put it into that
folder, or take `light-sensor` out of the list. `noctalia` is compiled on your computer, which takes a while; when
pacman asks whether to remove the original `noctalia`, answer `y`, because Enter means no and stops the installation.

Run the scripts as your normal user; they ask for the password when they need root. `./install.sh -y` answers yes to
everything. Packages are built on your computer with `makepkg` and installed with `pacman`. If a build fails, nothing of that
part is installed.

## Your own settings

Nothing is tied to one computer. Monitors (unless you use [monitors](monitors)), workspaces, keyboard layouts, mouse and cursor are set in one file,
`~/.config/hypr/galaxybook6/local.lua`, which the installer of `hyprland` makes from
[local.lua.example](hyprland/local.lua.example) and never overwrites.

## Going back

```sh
cd galaxybook6-ultra-linux/fn-keys
./uninstall.sh
```

Packages are removed or replaced by the original ones; other packages that pacman installed as their dependencies stay. Files that were there before are brought back; if you have changed one
of our files, your version is kept next to it with the ending `.yours`. If something went badly wrong:

* No desktop after login: Ctrl+Alt+F3, log in, `sudo rm /usr/local/bin/Hyprland`.
* Hyprland reports config errors: `cp ~/.config/hypr/hyprland.lua.bak-galaxybook6 ~/.config/hypr/hyprland.lua`.
* Noctalia does not start: `sudo pacman -S noctalia`.
* Trouble while booting: choose an older snapshot or the LTS kernel in the boot menu.

## Power and heat

Measured on the 140 W charger, average of the last 15 seconds under full load:

| Profile | CPU alone | NVIDIA alone | Both together |
|---|---|---|---|
| performance | 73 W, 91 °C | 90 W, 69 °C | CPU 24 W + NVIDIA 87 W |
| balanced | 28 W, 71 °C | 55 W, 58 °C | CPU 23 W + NVIDIA 57 W |
| power-saver | 12 W, 55 °C | 36 W, 52 °C | CPU 13 W + NVIDIA 55 W |

With a charging dock connected as well the numbers are the same (26 + 85 W together). Under both loads the firmware of the laptop
divides the power; the limits are not changed here. Clocks and details: [power-profiles](power-profiles#measured).

## What does not work, or only partly

* The camera gives 1280x720 in the virtual camera and is noisy in dim light: the picture is made by software. Intel's
  hardware processing is not used here, its module caused a kernel panic when it was unloaded.
* Camera colours are plain without Samsung's calibration, which may not be shared. [You can make it from your own driver](camera#factory-colours).
* The camera and the microphone light need a kernel series that is listed in the package (6.18, 7.3, 7.4). On any other
  kernel the camera is missing and the stock driver without the light is used, everything else keeps working.
* `fprintd-enroll` may delete the fingerprint of Windows Hello from the reader. See [fingerprint](fingerprint).
* Going to sleep takes about 3 seconds longer because of the NVIDIA driver. This is not changed.
* `hyprctl reload` by hand in the first 2 seconds after wake-up can crash Hyprland 0.57.2. `crash-lock` keeps the screen
  locked in that case.
* X11 has one scale for all screens, so with [x11-scale](x11-scale) an X11 program has the right size on the external screens and not on the laptop
  screen next to them.
* Holding the power button for 5 seconds and the Fn keys were checked on this model only.

## Secure Boot

The BIOS of this laptop has no key management: you can switch Secure Boot on and off and choose one of the built-in sets of
keys, but not enrol your own. `sbctl` needs that, so it cannot be used here. What works is **shim + MOK**: the signed `shim`
starts first, and your own key (Machine Owner Key) is added with `mokutil --import` and confirmed on the blue screen after
a restart.

* In the BIOS choose the key set "Secure Boot Supported OS". With "Windows only" shim is not accepted.
* The boot loader and every kernel have to be signed with that key as well, again after every update (a pacman hook).
* This repository does not set any of it up.

Kernel modules (camera, mic-led) built by DKMS have to be signed with a key your computer trusts, otherwise the kernel
refuses them while Secure Boot is on. DKMS signs with `/var/lib/dkms/mok.key` by default; how to enrol it depends on your
boot loader, see the [ArchWiki](https://wiki.archlinux.org/title/Unified_Extensible_Firmware_Interface/Secure_Boot).
With Secure Boot off there is nothing to do.

## How it was checked

The files here are cleaned-up versions, prepared for publishing. **They were tested in a virtual machine only**: every part was
built, installed and removed on a clean CachyOS, and the Hyprland config was run there with virtual monitors.

The laptop itself runs the owner's own builds of the same fixes, not these files. A virtual machine has no Samsung hardware,
so the camera, the light sensor, the Fn keys, the microphone light and the fingerprint reader were confirmed with those builds
only. The code is meant to be the same, but the cleaned-up packages have not been run on a real Galaxy Book yet.

**Not checked with real external monitors yet**: Galaxy Book Settings, the tray menu, `x11-scale` and the new rule for the Zoom preview run on the
laptop with its own screen. How they behave with a dock was tried with virtual monitors only.

**Checked in a virtual machine only, not on the laptop yet**: the see-through background of Galaxy Book Settings 1.2, "VRR off" in the settings and in the
menu 1.29, Monique 1.1.1 with the patch, and `update-guard`.

## Licenses

Our own files: [MIT](LICENSE), unless a file or its README says otherwise. Patches keep the license of the project they belong to. Authors, sources and what may not be
shared: [THIRD-PARTY.md](THIRD-PARTY.md).
