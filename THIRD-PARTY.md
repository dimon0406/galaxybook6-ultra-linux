# Where things come from

Files written for this repository are under the MIT license (see [LICENSE](LICENSE)). Everything below belongs to its
authors and keeps its own license. Sources of other projects are not copied here, except where the table says so: the
`PKGBUILD` files download them from the original place, and most of them check a pinned version.

| Folder | Built on | License | What is in this repository |
|---|---|---|---|
| `camera/galaxybook6-camera-dkms` | [z4ziggy/galaxybook6-camera](https://github.com/z4ziggy/galaxybook6-camera), commit `bf3cc93`; `ipu-bridge.c` of the Linux kernel | GPL-2.0 | packaging and `sc200pc-7.4.patch` (applies to `sc200pc.c`, GPL-2.0). The idea of hiding the raw nodes is from [MarcoGlauser/galaxybook6-ultra-camera](https://github.com/MarcoGlauser/galaxybook6-ultra-camera) |
| `camera/galaxybook6-libcamera-awb` | [libcamera](https://libcamera.org) 0.7.2 | LGPL-2.1-or-later | `0001-soft-awb-locus.patch` (applies to `src/ipa/simple/algorithms/awb.*`, LGPL-2.1-or-later) and packaging |
| `camera/v4l2-relayd` | [v4l2-relayd](https://gitlab.com/vicamo/v4l2-relayd) 0.2.0 by You-Sheng Yang; the AUR package by Ayla Ounce | GPL-2.0 | the changed `PKGBUILD` |
| `mic-led/galaxybook6-micled-dkms/drivers` | the driver `samsung-galaxybook` of the Linux kernel 6.18, 7.3 and 7.4 by Joshua Grisham, with contributions by Giulio Girardi; `firmware_attributes_class.h` of the kernel | GPL-2.0-or-later, see the SPDX line in each file | **changed copies** of the driver; every change is in `drivers/*/micled.patch` (applies to `drivers/platform/x86/samsung-galaxybook.c`) and `micled.inc`, both GPL-2.0-or-later |
| `fn-keys` | written here | `acpi-keyd.c` and the package: GPL-2.0-or-later | everything |
| `fingerprint/libfprint-egismoc-sdcp` | [itAlex240/libfprint-egismoc-sdcp](https://github.com/itAlex240/libfprint-egismoc-sdcp), commit `3042c86`, a fork of [TenSeventy7/libfprint-egismoc-sdcp](https://github.com/TenSeventy7/libfprint-egismoc-sdcp) and [libfprint](https://fprint.freedesktop.org) | LGPL-2.1-or-later | the `PKGBUILD`, based on the one of the project |
| `autoscroll` | [docloulou/Wayland-Wheeltani](https://github.com/docloulou/Wayland-Wheeltani) 1.4.0, commit `d316b7d` | 0BSD | `gb6-overlay.patch`, `gb6-jitter.patch`, `gb6-grab.patch` (apply to `crates/`), and our own programs around it (MIT) |
| `noctalia` | [noctalia-dev/noctalia](https://github.com/noctalia-dev/noctalia) 5.8.0 | MIT | the patches in `noctalia-galaxybook6/patches` (MIT) and a `PKGBUILD` based on the Arch Linux package (Peter Jung, Robin Candau; Arch packaging is 0BSD) |
| `power-profiles` | [power-profiles-daemon](https://gitlab.freedesktop.org/upower/power-profiles-daemon) 0.30 by Bastien Nocera, Mario Limonciello and others | GPL-3.0-only | `governor-and-handlers.patch` (applies to `src/` and `tests/`, GPL-3.0-only) and a `PKGBUILD` |
| `monitors/monique-galaxybook6` | [Monique](https://github.com/ToRvaLDz/monique) 1.1.1 by Marco Migozzi, commit `2996409` | GPL-3.0-or-later | `galaxy-book.patch` (applies to `src/monique/`, GPL-3.0-or-later) and a `PKGBUILD` based on the one of the project |
| `monitors/files/display-switch` | written here, uses the modules of Monique | GPL-3.0-or-later | everything |
| `hyprland`, `glass-theme` | meant to be used on top of the CachyOS package `cachyos-hypr-noctalia` | our files: MIT | our own files only, none of the CachyOS config |
| `glass-theme/fonts` | [Onest](https://github.com/googlefonts/onest), The Onest Project Authors | SIL OFL 1.1, see `fonts/OFL.txt` | **a copy** of the font |
| `glass-theme/wallpapers`, `palettes` | made for this theme | MIT | everything |
| `galaxy-book-menu`, `x11-scale`, `update-guard`, `power-button`, `crash-lock` | written here | MIT | everything |

## Not included, because it may not be passed on

* **Light sensor firmware** (Intel and Samsung). `light-sensor` takes it out of the Samsung driver that you download yourself.
* **Samsung's factory calibration of the camera** (`SC200PC_KAFC917_PTL.aiqb`) and everything computed from it.
  `camera/calibration` makes the same from your own copy.
* **Intel's camera HAL** and its closed libraries. Nothing here needs them.

Samsung, Galaxy Book, Intel, NVIDIA and the other names are trademarks of their owners. This is a personal project, not
connected to any of them.
