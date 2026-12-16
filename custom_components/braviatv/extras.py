"""Parse the Bravia REST answers behind the extra entities.

Shapes from Sony's BRAVIA REST API reference (pro-bravia.sony.net) and pybravia:

    system/getPowerSavingMode          -> {"mode": "off" | "low" | "high" | "pictureOff"}
    audio/getSoundSettings (outputTerminal, v1.1)
                                       -> [{"target": "outputTerminal", "currentValue": "speaker"}]
    video/getPictureQualitySettings (v1.0, target "")
                                       -> [{"target": "pictureMode", "currentValue": "cinema",
                                            "isAvailable": true,
                                            "candidate": [{"value": "vivid"}, ...]},
                                           {"target": "brightness", "currentValue": "30",
                                            "candidate": [{"min": 0, "max": 50, "step": 1}]}, ...]

pybravia returns an empty answer when the TV doesn't support a call, so empty
means "not supported" (the entity is then unavailable).

No Home Assistant imports.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

POWER_SAVING_MODES = {
    "off": "Off",
    "low": "Low",
    "high": "High",
    "pictureOff": "Picture off",
}
POWER_SAVING_CODES = {name: code for code, name in POWER_SAVING_MODES.items()}
PICTURE_OFF = "pictureOff"

SOUND_OUTPUTS = {
    "speaker": "TV speakers",
    "speaker_hdmi": "TV speakers and audio system",
    "hdmi": "Audio system (HDMI)",
    "audioSystem": "Audio system",
}

# TV value -> HA enum state (translation keys must be snake_case).
SOUND_OUTPUT_STATES = {
    "speaker": "speaker",
    "speaker_hdmi": "speaker_hdmi",
    "hdmi": "hdmi",
    "audioSystem": "audio_system",
}

# Names for picture mode values seen in Sony's docs and community reports.
# Unknown values are turned into words from their camelCase.
PICTURE_MODE_NAMES = {
    "vivid": "Vivid",
    "standard": "Standard",
    "cinema": "Cinema",
    "cinemaPro": "Cinema Pro",
    "cinemaHome": "Cinema Home",
    "custom": "Custom",
    "game": "Game",
    "graphics": "Graphics",
    "sports": "Sports",
    "animation": "Animation",
    "photoVivid": "Photo Vivid",
    "photoStandard": "Photo Standard",
    "photoOriginal": "Photo Original",
    "photoCustom": "Photo Custom",
    "dolbyVisionBright": "Dolby Vision Bright",
    "dolbyVisionDark": "Dolby Vision Dark",
    "dolbyVisionVivid": "Dolby Vision Vivid",
    # Values the XR-65A80J reports while Dolby Vision plays (seen 2026-12-16).
    "dvBright": "Dolby Vision Bright",
    "dvDark": "Dolby Vision Dark",
    "dvVivid": "Dolby Vision Vivid",
    "IMAXEnhanced": "IMAX Enhanced",
    "netflixAdaptive": "Netflix Adaptive",
    "professional": "Professional",
    "calibrated": "Calibrated",
}

PICTURE_MODE = "pictureMode"


def humanize(value: str) -> str:
    """'dolbyVisionBright' -> 'Dolby Vision Bright'."""
    if value in PICTURE_MODE_NAMES:
        return PICTURE_MODE_NAMES[value]
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", value).replace("_", " ").split()
    return " ".join(w[:1].upper() + w[1:] for w in words) or value


@dataclass
class PictureSetting:
    """One picture quality setting."""

    target: str
    value: str | None
    available: bool = True
    candidates: list[str] = field(default_factory=list)
    minimum: float | None = None
    maximum: float | None = None
    step: float | None = None


def parse_picture_settings(result: Any) -> dict[str, PictureSetting]:
    """Turn getPictureQualitySettings' result list into {target: setting}."""
    settings: dict[str, PictureSetting] = {}
    if not isinstance(result, list):
        return settings
    for item in result:
        if not isinstance(item, dict) or not (target := item.get("target")):
            continue
        setting = PictureSetting(
            target=target,
            value=None if item.get("currentValue") is None else str(item["currentValue"]),
            available=bool(item.get("isAvailable", True)),
        )
        for cand in item.get("candidate") or []:
            if not isinstance(cand, dict):
                continue
            if "value" in cand:
                setting.candidates.append(str(cand["value"]))
            elif "min" in cand or "max" in cand:
                setting.minimum = cand.get("min")
                setting.maximum = cand.get("max")
                setting.step = cand.get("step")
        settings[target] = setting
    return settings


def picture_mode_options(settings: dict[str, PictureSetting]) -> dict[str, str]:
    """{display name: value} for the picture modes the TV offers now."""
    mode = settings.get(PICTURE_MODE)
    if mode is None:
        return {}
    values = list(mode.candidates)
    if mode.value is not None and mode.value not in values:
        values.append(mode.value)
    return {humanize(v): v for v in values}


def picture_attributes(settings: dict[str, PictureSetting]) -> dict[str, str | None]:
    """Current values of the other picture settings, for state attributes."""
    return {
        _snake(target): s.value
        for target, s in sorted(settings.items())
        if target != PICTURE_MODE
    }


def parse_sound_output(result: Any) -> str | None:
    """pybravia's get_sound_settings gives the currentValue string ('' if none)."""
    if isinstance(result, str) and result:
        return result
    return None


def sound_output_name(value: str | None) -> str | None:
    """'hdmi' -> 'Audio system (HDMI)'; unknown values pass through."""
    if value is None:
        return None
    return SOUND_OUTPUTS.get(value, value)


def _snake(name: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", name).lower()
