# Camera

The built-in camera (sensor SmartSens SC200PC, ACPI id `SSLC2000`) has no driver in the kernel. This part adds it.

| Package | What it does |
|---|---|
| `galaxybook6-camera-dkms` | sensor driver and a patched `ipu-bridge` for kernels 6.18, 7.3 and 7.4; hides the 32 raw nodes from programs |
| `v4l2-relayd`, `galaxybook6-vcam` | the virtual camera "Galaxy Book Camera" for programs without PipeWire support (Telegram, Discord, Zoom, Chrome). The real camera is on only while somebody uses it |
| `galaxybook6-libcamera-awb` | optional: better white balance, needs the factory colours below |

```sh
./install.sh                         # driver and virtual camera
./install.sh --no-virtual-camera     # driver only
./uninstall.sh
```

Restart afterwards. To check: `cam -l` (package libcamera-tools), or choose "Galaxy Book Camera" in a video call.

## Factory colours

Without calibration the colours are plain. Samsung's calibration may not be shared, but you can take it from your own driver:

1. Get the camera driver of your laptop: from your Windows partition (search `C:\Windows\System32\DriverStore` for the file
   `SC200PC_KAFC917_PTL.aiqb`) or from the driver downloads for your model on Samsung's support page (unpack the archive).
2. `./calibration/make-calibration.py /path/to/SC200PC_KAFC917_PTL.aiqb`
3. `./install.sh --white-balance`

The files made in step 2 are for your own use, please do not publish them.

## New kernel series

`ipu-bridge.c` has to match the kernel series. When a new series arrives (7.5, say), a message appears during the update and
the camera is missing on that kernel. To add it: put the series into `_bridges` in `galaxybook6-camera-dkms/PKGBUILD`, add the
matching `ipu-bridge-*.c` line to `source` with its checksum, and run `./install.sh` again.

After a libcamera update the white balance module switches itself off if the version does not fit; run
`./install.sh --white-balance` again.

## Based on

[z4ziggy/galaxybook6-camera](https://github.com/z4ziggy/galaxybook6-camera). The same author has
[another project](https://github.com/z4ziggy/galaxybook6-ultra-camera) that uses Intel's hardware processing and closed
libraries for a better picture. Use one or the other, not both.
