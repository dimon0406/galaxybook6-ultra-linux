/*
 * Mic mute LED on Fn+F10 (galaxybook6-micled-dkms).
 * The same SCAI/CSFI requests Samsung's Windows service uses
 * (SamsungSystemSupportEngine, ModuleMicKbdLedCtrl::OnSupport / SetMuteLed):
 *   support: safn 0x5843, sasb 0x8a, gunm 0x80 -> guds[2] bit 7 (valid) + bit 0 (LED present)
 *   set:     safn 0x5843, sasb 0x8a, gunm 0x86, guds[0] 0x82, guds[1] 1 = on / 0 = off
 * Checked on NP960UJH by hand before this patch. Any failure only skips the LED.
 * The 0x8a function block must be enabled first (stock GB_SASB_BLOCK_RECORDING feature enable in
 * galaxybook_block_recording_init), so the LED is set up after the firmware attributes.
 */
#define GB_GUNM_MICMUTE_LED_SUPPORT  0x80
#define GB_GUNM_MICMUTE_LED_SET      0x86
#define GB_GUDS_MICMUTE_LED          0x82
#define GB_MICMUTE_LED_SUPPORT_BITS  (BIT(7) | BIT(0))

static int micmute_led_acpi_set(struct samsung_galaxybook *galaxybook, bool on)
{
	struct sawb buf = {};

	buf.safn = GB_SAFN;
	buf.sasb = GB_SASB_BLOCK_RECORDING;
	buf.gunm = GB_GUNM_MICMUTE_LED_SET;
	buf.guds[0] = GB_GUDS_MICMUTE_LED;
	buf.guds[1] = on ? 1 : 0;

	return galaxybook_acpi_method(galaxybook, GB_ACPI_METHOD_SETTINGS,
				      &buf, GB_SAWB_LEN_SETTINGS);
}

static int micmute_led_store(struct led_classdev *led, enum led_brightness brightness)
{
	struct samsung_galaxybook *galaxybook =
		container_of(led, struct samsung_galaxybook, micmute_led);

	return micmute_led_acpi_set(galaxybook, brightness != LED_OFF);
}

static void galaxybook_micmute_led_init(struct samsung_galaxybook *galaxybook)
{
	struct sawb buf = {};
	int err;

	buf.safn = GB_SAFN;
	buf.sasb = GB_SASB_BLOCK_RECORDING;
	buf.gunm = GB_GUNM_MICMUTE_LED_SUPPORT;

	err = galaxybook_acpi_method(galaxybook, GB_ACPI_METHOD_SETTINGS,
				     &buf, GB_SAWB_LEN_SETTINGS);
	if (err || (buf.guds[2] & GB_MICMUTE_LED_SUPPORT_BITS) != GB_MICMUTE_LED_SUPPORT_BITS) {
		dev_info(&galaxybook->platform->dev, "mic mute LED not supported (err %d, 0x%02x)\n",
			 err, buf.guds[2]);
		return;
	}

	/* start from a known state: off; userspace sets the real mute state after login */
	if (micmute_led_acpi_set(galaxybook, false))
		return;

	galaxybook->micmute_led.name = "platform::micmute";
	galaxybook->micmute_led.max_brightness = 1;
	galaxybook->micmute_led.brightness_set_blocking = micmute_led_store;

	err = devm_led_classdev_register(&galaxybook->platform->dev, &galaxybook->micmute_led);
	if (err) {
		dev_warn(&galaxybook->platform->dev, "failed to register mic mute LED, error %d\n", err);
		return;
	}
	galaxybook->has_micmute_led = true;
	dev_info(&galaxybook->platform->dev, "mic mute LED registered (platform::micmute)\n");
}

/* after sleep the EC may forget the LED: send the last state again */
static int galaxybook_resume(struct device *dev)
{
	struct samsung_galaxybook *galaxybook = dev_get_drvdata(dev);

	bool on;

	if (!galaxybook || !galaxybook->has_micmute_led)
		return 0;
	on = galaxybook->micmute_led.brightness != LED_OFF;
	if (micmute_led_acpi_set(galaxybook, on) &&
	    !galaxybook_enable_acpi_feature(galaxybook, GB_SASB_BLOCK_RECORDING))
		micmute_led_acpi_set(galaxybook, on);
	return 0;
}

static DEFINE_SIMPLE_DEV_PM_OPS(galaxybook_pm_ops, NULL, galaxybook_resume);

