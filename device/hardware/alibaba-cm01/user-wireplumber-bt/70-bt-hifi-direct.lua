-- CM-01 Broadcom BCM4345C5 (UART0 1.5Mbps) Bluetooth speaker tuning.
-- Prioritizes rock-solid SBC-XQ / SBC / CBR-AAC with generous buffering to avoid
-- A2DP stuttering when Wi-Fi shares the 2.4 GHz radio.
bluez_monitor.properties = bluez_monitor.properties or {}
bluez_monitor.properties["bluez5.enable-sbc-xq"] = true
bluez_monitor.properties["bluez5.codecs"] = "[ sbc_xq sbc aac ]"
bluez_monitor.properties["bluez5.a2dp.aac.bitratemode"] = 0
bluez_monitor.properties["bluez5.roles"] = "[ a2dp_sink ]"
bluez_monitor.properties["bluez5.headset-roles"] = "[ ]"
bluez_monitor.properties["bluez5.auto-connect"] = "[ a2dp_sink ]"
bluez_monitor.properties["bluez5.hw-volume"] = "[ a2dp_sink ]"
bluez_monitor.properties["with-logind"] = false

bluez_monitor.rules = bluez_monitor.rules or {}
table.insert(bluez_monitor.rules, {
  matches = {
    { { "node.name", "matches", "bluez_input.*" } },
  },
  apply_properties = {
    ["resample.quality"] = 4,
    ["resample.disable"] = false,
    ["node.pause-on-idle"] = false,
  },
})
