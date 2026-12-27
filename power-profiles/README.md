# Power profiles

Switching the profile sets everything at once, wherever you switch it: the panel, the [menu](../galaxy-book-menu),
`powerprofilesctl`.

| Profile | CPU governor | Energy preference | Samsung firmware |
|---|---|---|---|
| performance | `performance` | `performance` | performance |
| balanced | `powersave` | `balance_performance` (on battery `balance_power`) | balanced |
| power-saver | `powersave` | `power` | quiet |

The same is applied again at login, after sleep, and when the charger is plugged in or out. The profile itself is never changed
for you. Your choice is written to the disk the moment you switch, and comes back after a restart, also when the power was cut. No clocks are fixed, no limits are raised, and the NVIDIA card still goes to sleep when nothing uses it.

```sh
./install.sh
./uninstall.sh
```

## Why a patched daemon

`governor-and-handlers.patch` is for [power-profiles-daemon](https://gitlab.freedesktop.org/upower/power-profiles-daemon) 0.30.

* With the `performance` governor the kernel refuses every energy preference except `performance`. If a script sets that
  governor after the daemon, the next switch to `balanced` fails. The order is only right inside the daemon.
* This laptop has two platform profile handlers, the Samsung firmware and Intel's power slider. The common file
  `/sys/firmware/acpi/platform_profile` lacks `quiet`; the patch sets each handler.
* The daemon stored a switch that the firmware had made by itself as if it were your choice, and `balanced` was still there after
  the next restart. Now only your own choice is stored.
* After a restart a program that asks for `performance` while it runs (`powerprofilesctl launch`) left `balanced` behind when it
  ended. Now the chosen profile returns.
* `performance` to `power-saver` could jump on to `balanced`, because the daemon took its own change for somebody else's.

The package `power-profiles-daemon` stays installed. A drop-in for its service starts the patched program instead.
Every switch is in the log with its reason: `journalctl -b -u power-profiles-daemon`.

## Measured

Laptop on the 140 W Samsung charger, no dock, linux-cachyos 7.4.0, NVIDIA 620.85. A calculation on all 16 CPU threads for
30 seconds, on the NVIDIA card (OpenCL) for 25, on both for 45. Average of the last 15 seconds; "P" are the fast cores.
Measured with the owner's build of this package.

| Profile | Load | CPU | P cores | CPU temp. | NVIDIA | NVIDIA clock | NVIDIA temp. |
|---|---|---|---|---|---|---|---|
| performance | CPU | 73 W | 4.4 GHz | 91 °C | | | |
| performance | NVIDIA | 12 W | 4.3 GHz | 88 °C | 90 W | 2527 MHz | 69 °C |
| performance | both | 24 W | 2.2 GHz | 78 °C | 87 W | 2441 MHz | 78 °C |
| balanced | CPU | 28 W | 2.4 GHz | 71 °C | | | |
| balanced | NVIDIA | 7 W | 2.0 GHz | 68 °C | 55 W | 1865 MHz | 58 °C |
| balanced | both | 23 W | 2.2 GHz | 72 °C | 57 W | 2017 MHz | 66 °C |
| power-saver | CPU | 12 W | 1.3 GHz | 55 °C | | | |
| power-saver | NVIDIA | 3 W | 1.0 GHz | 52 °C | 36 W | 1537 MHz | 52 °C |
| power-saver | both | 13 W | 1.3 GHz | 64 °C | 55 W | 1948 MHz | 65 °C |

* In `performance` the card gets its full 90 W. It is held back by that power limit only, not by heat.
* `performance` peaked at 96 °C on the CPU, and the CPU slowed down for heat for about 3.5 seconds of the 30.
* Under both loads the CPU drops to about 25 W and the card keeps its share. It is not heat: the CPU is cooler then than alone.
  The CPU limits did not move either, they read 65 and 80 W all through the load. So the split is made below them, by the
  firmware of the laptop, and this package leaves it alone.
* A dock with its own charger next to the Samsung one changes nothing (`performance`, second run): CPU alone 75 W, card alone
  84 W, both 26 + 85 W. The battery was not used in either run.
* The profile and everything it sets were the same before and after sleep, checked with `performance` and `power-saver`.
* The card was asleep 12 seconds after the load, in every profile.
