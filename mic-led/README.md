# Microphone light

The key Fn+F10 has a light that the kernel driver `samsung-galaxybook` does not know about. This package builds the driver with
a small addition: the standard LED `platform::micmute`. The change is in `galaxybook6-micled-dkms/drivers/*/micled.patch`.

```sh
./install.sh
./uninstall.sh
```

Restart afterwards. The light follows the microphone through the service in [fn-keys](../fn-keys), so install that too.

Supported kernels: 6.18, 7.3, 7.4. On any other the stock driver stays in use and there is simply no light.
