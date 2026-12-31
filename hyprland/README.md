# Hyprland config

Goes on top of the CachyOS desktop (`cachyos-hypr-noctalia`), whose files stay as they are: only a block of two lines is added
at the end of `hyprland.lua`. If Hyprland does not accept it, the old file comes back by itself.

```sh
./install.sh
./uninstall.sh
```

Then put your monitors, keyboard and mouse into `~/.config/hypr/galaxybook6/local.lua`
([example](local.lua.example)) and log in again.

* **Workspaces**: 5 on every monitor, Super+1…5 for the monitor under the cursor, Super+Shift+1…5 moves a window.
* **Dock**: windows of a monitor that is gone move to one that is there, and return to their place when it is back.
* **Super+H** hides a window, Super+Shift+H brings it back. **Super+F** fills the screen but the program keeps its tabs.
* **Super+Shift+arrows** move a window one step, over the edge to the next monitor.
* **Touchpad**: 3 fingers sideways change the workspace, up opens the overview (needs [noctalia](../noctalia)), down closes it;
  4 fingers up full screen, down back or hide. Off in full-screen games.
* **Zoom**: while you share the screen, the toolbar, its menus and drawing take clicks and can be moved; the preview before a meeting
  opens in full size, with [x11-scale](../x11-scale) and without it.
* **Steam**: notifications on the desktop take clicks, also while another program is active, and the chat they open is shown even if it is
  on another workspace. The overlay in games is not touched.
* Hyprland runs on the Intel graphics, so the NVIDIA card can sleep.
* Two-finger right click, no tap to click (change it in `local.lua`).
* Noctalia: fingerprint on the lock screen, lock after 5 minutes, screen off after 10, sleep after 15.

Removed: the CachyOS gesture "3 fingers down closes the window" and its workspace shortcuts beyond 5.
