# BraviaHA

A custom version of Home Assistant's **Sony Bravia TV** integration (`braviatv`) with extra entities. It's a
copy of the core integration from HA **2026.12.2** and uses the same domain, so it overrides the built-in one and
your existing Bravia config entry and entities keep working.

## Extra entities

All come from the TV's REST API (the same connection the core integration already uses, polled every 10 s while
the TV is on).

| Entity | What it does | REST call |
|---|---|---|
| `switch.<tv>_picture_off` | Screen off while sound keeps playing (for example music through the AV receiver). Off goes back to the power saving mode used before | `system/setPowerSavingMode` `pictureOff` |
| `select.<tv>_power_saving_mode` | Off / Low / High / Picture off | `system/get/setPowerSavingMode` |
| `select.<tv>_picture_mode` | Picture mode (Vivid, Standard, Cinema, Custom, Dolby Vision …). The options are what the TV offers right now. Attributes: the other picture settings (brightness, colour temperature …) | `video/get/setPictureQualitySettings` |
| `sensor.<tv>_sound_output` | Where the TV sends its sound: TV speakers, audio system (HDMI/eARC) … | `audio/getSoundSettings` `outputTerminal` |

The entities are unavailable while the TV is off, or if the TV doesn't answer that call. Picture quality settings
support varies by model.

## Install (Marketplace)

1. Marketplace → ⋮ → Custom repositories → add `https://github.com/mauko/BraviaHA`, type Integration.
2. Install "Sony Bravia TV (extended)", then restart Home Assistant.
3. HA logs a "custom integration overrides core braviatv" warning. That's expected.

To go back to the built-in integration, uninstall it in Marketplace and restart.

After an HA update, refresh the copy from the new core version before restarting.

## Tests

```
pytest tests/test_extras.py          # parsers, no Home Assistant needed
pytest tests                         # with homeassistant + pytest-homeassistant-custom-component installed
```

## License

Apache 2.0, like Home Assistant.
