# Updates leave our packages alone

Some packages of this repository have the name of a package in the AUR or could be replaced by one. `paru`, `yay` or the update tray of CachyOS (Cachy-Update) would
then put the original one in their place, and the fixes would be gone without a word.

```sh
./install.sh
./uninstall.sh
```

* Adds the packages to `IgnorePkg`: a file `/etc/pacman.d/galaxybook6-own.conf` and one `Include` line in `/etc/pacman.conf`. Everything else is
  updated as usual, and pacman says "ignoring package upgrade" for ours.
* `galaxybook6-own news` shows what has come out where they come from (new version of the original, new commits). Then `git pull` here, and run the
  `install.sh` of that part again when it has been moved to the new version.
* `galaxybook6-own guard` prints packages that are not protected.

Installing a package file (`pacman -U`, and so every `install.sh` here) still works. Checked in a virtual machine only.
