if libcamera_monitor then
  libcamera_monitor.enabled = false
end

alsa_monitor.properties = alsa_monitor.properties or {}
alsa_monitor.properties["alsa.reserve"] = false
alsa_monitor.rules = alsa_monitor.rules or {}

-- Disable HDMI audio card so built-in TAS5805M speaker is always default sink
table.insert(alsa_monitor.rules, {
  matches = {
    { { "device.name", "matches", "alsa_card.platform-hdmi-sound*" } },
  },
  apply_properties = {
    ["device.disabled"] = true,
  },
})

-- Configure CM-01 TAS5805M speaker output (48kHz S32LE stereo PBTL)
table.insert(alsa_monitor.rules, {
  matches = {
    { { "node.name", "matches", "alsa_output.platform-sound-tas5805m*" } },
  },
  apply_properties = {
    ["node.pause-on-idle"] = false,
    ["session.suspend-timeout-seconds"] = 0,
    ["audio.format"] = "S32LE",
    ["audio.rate"] = 48000,
    ["audio.channels"] = 2,
    ["api.alsa.period-size"] = 1024,
    ["api.alsa.headroom"] = 4096,
    ["priority.driver"] = 2000,
    ["priority.session"] = 2000,
  },
})

-- Disable direct PipeWire capture on CM01Speaker so thinksmart-mic exclusively owns hw:CM01Speaker,1
table.insert(alsa_monitor.rules, {
  matches = {
    { { "node.name", "matches", "alsa_input.platform-sound-tas5805m*" } },
  },
  apply_properties = {
    ["node.disabled"] = true,
  },
})
