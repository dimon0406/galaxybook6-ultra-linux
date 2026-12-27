# Power button

The fingerprint reader is in the power button, so it is easy to shut the laptop down by accident. This part tells systemd to
ignore a short press. Holding the button for 5 seconds shuts down.

```sh
./install.sh
./uninstall.sh
```

It is one file: `/etc/systemd/logind.conf.d/50-galaxybook6-power-key.conf`.

With [hyprland](../hyprland) and [noctalia](../noctalia) a short press locks the screen, sleeps or does nothing (choose in
the [menu](../galaxy-book-menu)). On the lock screen and in the first 3 seconds after wake-up it never does anything.
