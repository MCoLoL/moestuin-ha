"""Tests for the extra growing tips and their sources."""

import json

import pytest

from custom_components.moestuin.climate import ZONES
from custom_components.moestuin.const import LANGUAGES
from custom_components.moestuin.crops import DATA_FILE, CropDatabase
from custom_components.moestuin.guide import guide_plant

EXPERT = json.loads(DATA_FILE.with_name("expert_tips.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("language", LANGUAGES)
def test_guide_shows_tip_with_source(language: str) -> None:
    """Every tip is in the guide in the language of the user, with a link to its source."""
    db = CropDatabase.load(language=language)
    seen = set()
    for crop_id in EXPERT["crops"]:
        plant = guide_plant(db, crop_id, language)
        assert plant["expert_source"]["url"].startswith("https://"), crop_id
        seen.add(plant["tips"]["expert"])
        if language not in ("nl", "en"):
            assert plant["tips"]["expert"] != EXPERT["crops"][crop_id]["tip"]["en"], crop_id
    assert len(seen) == len(EXPERT["crops"])


def test_other_crops_have_no_source() -> None:
    """A plant without such a tip has no source either."""
    plant = guide_plant(CropDatabase.load(), "potato", "nl")
    assert "expert" not in plant["tips"] and plant["expert_source"] is None


@pytest.mark.parametrize("zone", ZONES)
def test_tip_fits_the_climate(zone: str) -> None:
    """Where the seasons are turned around, the tip for fennel does not name a month."""
    tip = CropDatabase.load(zone=zone).get("fennel").tips["expert"]["nl"]
    assert "Zandgrond" in tip
    assert ("21 juni" in tip) == (zone in ("temperate", "continental", "cool", "nordic", "mild"))
    assert ("21 december" in tip) == (zone in ("temperate_south", "cool_south", "mild_south"))
