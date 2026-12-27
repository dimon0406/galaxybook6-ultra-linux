# Ambient light sensor

The sensor works only with Samsung's firmware for the Intel sensor hub. The firmware is closed and may not be shared, so you
have to download it yourself.

1. Open Samsung's support page for your model (the archive we used is from the page of the NP960UJH-XG7UK) and download
   **Motion sensor driver**, version 5.8.58.0. The file is called `BASW-A3934A1A_1063.ZIP`.
2. `./install.sh /path/to/BASW-A3934A1A_1063.ZIP`
3. Restart. To check: `monitor-sensor --light`

The script checks that it is exactly the tested file and that the laptop is a Galaxy Book6 Ultra, takes one file out of it and
makes a package. The kernel loads it at every start; nothing is written into the laptop, and `./uninstall.sh` followed by a
restart brings the old state back.

Do not pass on the package you built: it contains Samsung's file.

Automatic brightness and the keyboard light are in the [Galaxy Book menu](../galaxy-book-menu).
