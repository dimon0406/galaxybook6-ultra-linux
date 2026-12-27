# Autoscroll

Hold the mouse wheel and move the mouse to scroll, in every program. A short press is still a middle click. Based on
[Wayland-Wheeltani](https://github.com/docloulou/Wayland-Wheeltani), with patches and a manager around it:

* a mark where you pressed the wheel, and an arrow cursor in Hyprland;
* any USB or Bluetooth mouse is picked up by itself;
* in games and full-screen programs it steps aside and the mouse goes straight to the program;
* Ctrl+Alt+Esc releases stuck mouse buttons (with the folder [hyprland](../hyprland)).

```sh
./install.sh
./uninstall.sh
```

Settings: `~/.config/galaxybook6-autoscroll/settings.toml`, or the Galaxy Book menu. A game that is not recognised: write
`game NAME` into `~/.config/galaxybook6-gaming/exclude.conf`, `not-a-game NAME` for the opposite.

| Patch (all for Wayland-Wheeltani 1.4.0) | What it does |
|---|---|
| `gb6-overlay.patch` | reports the scrolling to the mark; the scroll stays in the window where the wheel was pressed |
| `gb6-jitter.patch` | tiny movements of a resting mouse do not keep the computer awake |
| `gb6-grab.patch` | the mouse is taken over only when no button is held; reports sent clicks to the manager |
