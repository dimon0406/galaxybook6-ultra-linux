import sys
src, inc, out = sys.argv[1:4]
s = open(src).read(); add = open(inc).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)
rep("\tstruct led_classdev kbd_backlight;\n", "\tstruct led_classdev kbd_backlight;\n\tstruct led_classdev micmute_led;\n\tbool has_micmute_led;\n")
rep("/*\n * Battery Extension", add + "/*\n * Battery Extension")
rep("\tgalaxybook->platform = pdev;\n", "\tgalaxybook->platform = pdev;\n\tplatform_set_drvdata(pdev, galaxybook);\n")
rep("\t\t\t\t     \"failed to initialize firmware-attributes\\n\");\n",
    "\t\t\t\t     \"failed to initialize firmware-attributes\\n\");\n\n\tgalaxybook_micmute_led_init(galaxybook);\n")
rep("\t\t.acpi_match_table = galaxybook_device_ids,\n", "\t\t.acpi_match_table = galaxybook_device_ids,\n\t\t.pm = pm_sleep_ptr(&galaxybook_pm_ops),\n")
rep('MODULE_LICENSE("GPL");', 'MODULE_LICENSE("GPL");\nMODULE_VERSION("micled-1.1");')
open(out, 'w').write(s)
