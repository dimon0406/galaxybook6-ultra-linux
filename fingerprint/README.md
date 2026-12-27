# Fingerprint reader

The reader (`1c7a:05d5`, in the power button) needs a fork of libfprint. This part builds it and fixes the reader after sleep.

```sh
./install.sh            # reader only
./install.sh --sudo     # also ask for a finger in sudo; the password always works
./uninstall.sh
```

**Before you enrol a finger, read this if you also use Windows.** The reader keeps the fingerprints itself and shares them
with Windows Hello. `fprintd-enroll` and `fprintd-delete` (and the buttons in desktop settings) may delete the Windows
fingerprint from it. On the test laptop these two commands were therefore never used: an existing Windows fingerprint was
linked to fprintd instead, as described in issue 5 of abdallah-alkanani/libfprint-egismoc-sdcp. Enrolling under Linux is the
normal way of fprintd, but we have not tried it on this model.

What else is changed:

* `fprintd` is stopped before sleep. One that was started earlier does not answer after wake-up; the next request starts a
  fresh one.
* With `--sudo`: while the lid is closed (on a dock) `sudo` asks for the password at once and does not wait for a finger.

Fingerprint on the lock screen: `fingerprint = true` in the section `[lockscreen]` of Noctalia, included in
[hyprland](../hyprland).

`uninstall.sh` puts the original libfprint back and does not touch stored fingerprints.
