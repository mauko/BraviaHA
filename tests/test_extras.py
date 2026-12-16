"""Tests for the Bravia REST answer parsers (no Home Assistant needed)."""

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "bravia_extras", ROOT / "custom_components" / "braviatv" / "extras.py"
)
extras = importlib.util.module_from_spec(_spec)
sys.modules["bravia_extras"] = extras
_spec.loader.exec_module(extras)

# Shape from Sony's getPictureQualitySettings reference.
PICTURE_RESULT = [
    {
        "target": "pictureMode",
        "currentValue": "cinema",
        "isAvailable": True,
        "candidate": [
            {"value": "vivid"},
            {"value": "standard"},
            {"value": "cinema"},
            {"value": "custom"},
            {"value": "dolbyVisionBright"},
        ],
    },
    {
        "target": "brightness",
        "currentValue": "30",
        "isAvailable": True,
        "candidate": [{"min": 0, "max": 50, "step": 1}],
    },
    {"target": "colorTemperature", "currentValue": "expert1", "candidate": [{"value": "cool"}]},
    {"currentValue": "x"},
    "junk",
]


def test_parse_picture_settings():
    settings = extras.parse_picture_settings(PICTURE_RESULT)
    assert set(settings) == {"pictureMode", "brightness", "colorTemperature"}
    mode = settings["pictureMode"]
    assert mode.value == "cinema"
    assert mode.candidates[:3] == ["vivid", "standard", "cinema"]
    bright = settings["brightness"]
    assert (bright.minimum, bright.maximum, bright.step) == (0, 50, 1)


@pytest.mark.parametrize("result", [[], None, {}, "x"])
def test_parse_picture_settings_unsupported(result):
    assert extras.parse_picture_settings(result) == {}


def test_picture_mode_options():
    settings = extras.parse_picture_settings(PICTURE_RESULT)
    assert extras.picture_mode_options(settings) == {
        "Vivid": "vivid",
        "Standard": "standard",
        "Cinema": "cinema",
        "Custom": "custom",
        "Dolby Vision Bright": "dolbyVisionBright",
    }


def test_current_mode_missing_from_candidates_is_kept():
    settings = extras.parse_picture_settings(
        [{"target": "pictureMode", "currentValue": "game", "candidate": [{"value": "vivid"}]}]
    )
    assert extras.picture_mode_options(settings) == {"Vivid": "vivid", "Game": "game"}


def test_picture_attributes():
    settings = extras.parse_picture_settings(PICTURE_RESULT)
    assert extras.picture_attributes(settings) == {
        "brightness": "30",
        "color_temperature": "expert1",
    }


@pytest.mark.parametrize(
    ("value", "name"),
    [
        ("cinema", "Cinema"),
        ("dolbyVisionDark", "Dolby Vision Dark"),
        ("dvBright", "Dolby Vision Bright"),
        ("IMAXEnhanced", "IMAX Enhanced"),
        ("someNewMode", "Some New Mode"),
        ("hdr_vivid", "Hdr Vivid"),
    ],
)
def test_humanize(value, name):
    assert extras.humanize(value) == name


def test_sound_output():
    assert extras.parse_sound_output("hdmi") == "hdmi"
    assert extras.parse_sound_output("") is None
    assert extras.parse_sound_output(None) is None
    assert extras.sound_output_name("audioSystem") == "Audio system"
    assert extras.sound_output_name("other") == "other"
    assert extras.SOUND_OUTPUT_STATES["audioSystem"] == "audio_system"


def test_power_saving_names_round_trip():
    for code, name in extras.POWER_SAVING_MODES.items():
        assert extras.POWER_SAVING_CODES[name] == code
