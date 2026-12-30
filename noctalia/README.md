# Noctalia with patches

Replaces the package `noctalia` 5.8.0 with the same version plus the patches below. All of them are for
[noctalia-dev/noctalia](https://github.com/noctalia-dev/noctalia) and under its MIT license.

```sh
./install.sh        # 10-15 minutes of building
./uninstall.sh      # the original package again
./rebuild.sh        # after a new Noctalia release: moves the patches and builds
```

While the patched package is installed, updates of the package `noctalia` do not replace it.

| Patch | What it does |
|---|---|
| 0001, 0002, 0004 | dock: dragging starts at once and is smooth, no flicker when pinned programs change; other programs can see Do Not Disturb |
| 0003 | a closed player leaves the media tab |
| 0005 | software brightness for external monitors without DDC |
| 0006, 0010, 0012, 0013 | control center tab **Commands**: a list of your Hyprland shortcuts with search, and your own buttons from `~/.config/noctalia/galaxybook6-actions.conf` |
| 0007, 0016 | lock screen: with the lid closed only the password, the finger again when it opens |
| 0008, 0009 | a switch "Reopen programs" for a helper that is not part of this repository; without it the switch is hidden |
| 0011 | nested tray menus open next to their row |
| 0014, 0015 | shows who keeps the session awake; the window of the Claude app alone does not |
| 0017 | power button and lid: locks at once, without the animation |
| 0018, 0019, 0020 | workspace overview with live windows and a strip of hidden ones, follows 3 fingers (needs [hyprland](../hyprland)) |
| 0021 | one command that closes every overlay |
| 0022, 0024 | battery: watts with a sign and the time left, measured by the charge counter; while charging the time up to your charge limit ("until 80%", "until full" at 100), and a new limit counts at once |
| 0023 | Power tab: how much the whole laptop uses ("System ~34 W") next to what goes into or out of the battery |
| 0025 | Power tab: buttons for the charge limit, the same ones as in the [Galaxy Book menu](../galaxy-book-menu), and a change in one shows in the other at once. Without that menu the UPower switch stays |
| 0026 | tray: a program can offer another menu for the right button. The Galaxy Book icon opens the pages of its settings window that way |
| 0027 | Power tab: the Galaxy Book menu is started when its charge limit is needed |

**System watts.** On battery this is simply the battery. On the charger it is the energy counter of the processor and memory, plus
the NVIDIA card while it is awake (it is not woken for this), plus the rest of the laptop, which is learnt while you are on
battery. Only root may read that counter, because fine readings can leak secrets, so the package has a small service,
`galaxybook6-power.socket`: it runs only while the tab is open and gives a rounded number.
