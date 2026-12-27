# Crash lock

Unplugging a dock or waking up can crash Hyprland 0.57.2. By default an emergency desktop then appears, **without a lock**.
This part changes that:

* Hyprland crashed: it starts again with your ordinary config, and the screen is locked. Noctalia asks for the password.
* Three crashes in two minutes: the emergency config is used (your config may be the cause), but locked too.
* Noctalia crashed: it is started again. If the screen was locked, it stays locked and the password window comes back.

If the password window does not come up, the screen stays locked; log in on Ctrl+Alt+F3.

```sh
./install.sh
./uninstall.sh
```

It works from the next login. Installed are `/usr/local/bin/Hyprland` (a small script that `start-hyprland` finds first),
two scripts in `/usr/local/lib/galaxybook6`, one line in `hyprland.lua` and the changed start of Noctalia in
`config/autostart.lua`.

Emergency exit: `sudo rm /usr/local/bin/Hyprland`.
