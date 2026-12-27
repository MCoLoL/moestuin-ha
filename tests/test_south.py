"""Tests for Australia and South Africa, where the seasons are half a year apart from those in Europe."""

from datetime import date, timedelta
import re

import pytest

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant

from custom_components.moestuin.activities import activities
from custom_components.moestuin.climate import (
    DESCRIPTIONS,
    feed_season,
    frost_season,
    pest_months,
    review_months,
    season_start,
    sow_season,
    water_season,
    zone_for,
)
from custom_components.moestuin.const import ACTIONS, LANGUAGES, SOUTHERN_ZONES, ZONES
from custom_components.moestuin.crops import CropDatabase
from custom_components.moestuin.example_gardens import describe, load_examples
from custom_components.moestuin.history import summarize
from custom_components.moestuin.jobs import Jobs
from custom_components.moestuin.locations import place_months
from custom_components.moestuin.pests import Pests
from custom_components.moestuin.south import SOUTHERN_PLACES, turn_month, turn_months, turn_text
from custom_components.moestuin.tips import Tips
from custom_components.moestuin.year_plan import default_year

DATABASES = {zone: CropDatabase.load(zone=zone) for zone in ("temperate", "mild", *SOUTHERN_ZONES)}


@pytest.mark.parametrize(
    ("place", "zone"),
    [
        ((-37.8, 144.96, 30), "mild_south"),  # Melbourne
        ((-33.87, 151.2, 20), "warm_south"),  # Sydney
        ((-27.47, 153.02, 20), "subtropical_south"),  # Brisbane
        ((-12.46, 130.84, 20), "tropical_south"),  # Darwin
        ((-42.88, 147.33, 20), "temperate_south"),  # Hobart
        ((-36.43, 148.4, 1700), "cool_south"),  # Thredbo
        ((-33.93, 18.42, 20), "warm_south"),  # Cape Town
        ((-26.2, 28.05, 1750), "mild_south"),  # Johannesburg, high but no higher than its surroundings
        ((-29.86, 31.02, None), "subtropical_south"),  # Durban, height unknown
        ((-29.6, 29.35, 2900), "cool_south"),  # the top of the Drakensberg
        ((-36.85, 174.76, 20), "temperate_south"),  # Auckland: no places there, but the right season
        ((-34.6, -58.4, 20), "temperate_south"),  # Buenos Aires
        ((-3.1, -60.0, 60), "tropical_south"),  # Manaus
    ],
)
def test_zone_for(place, zone) -> None:
    """A garden south of the equator gets a southern zone."""
    assert zone_for(*place) == zone


def test_every_place_is_in_its_own_zone() -> None:
    """No place is closer to another one, or typed with its coordinates swapped."""
    for name, lat, lon, zone, height in SOUTHERN_PLACES:
        assert zone_for(lat, lon, height) == f"{zone}_south", name
        assert -43.5 <= lat <= -12 and (113 <= lon <= 154 or 16 <= lon <= 33), name


def test_turning() -> None:
    """Months move by half a year, and only in the south."""
    assert [turn_month(m, "warm_south") for m in (1, 6, 7, 12)] == [7, 12, 1, 6]
    assert turn_months([3, 4, 9], "mild_south") == (3, 9, 10)
    assert turn_months([3, 4, 9], "mild") == (3, 4, 9)


@pytest.mark.parametrize(
    ("text", "language", "turned"),
    [
        ("Pas na half mei naar buiten, tegen een zuidmuur.", "nl", "Pas na half november naar buiten, tegen een noordmuur."),
        ("Sow in May or in April-May. May also get rust.", "en", "Sow in November or in October-November. May also get rust."),
        ("A warm south wall. Origin: South Africa.", "en", "A warm north wall. Origin: South Africa."),
        ("D'abord début avril, fin d'août et le mois de février.", "fr", "D'abord début octobre, fin de février et le mois d'août."),
        ("Un mur plein sud, avant le 21 juin.", "fr", "Un mur plein nord, avant le 21 décembre."),
        ("Eine warme Südwand, ab Ende März.", "de", "Eine warme Nordwand, ab Ende September."),
        ("Ad aprile o a febbraio, su un muro caldo a sud. Con formaggio.", "it", "A ottobre o ad agosto, su un muro caldo a nord. Con formaggio."),
    ],
)
def test_turn_text(text, language, turned) -> None:
    """Months and the side of the sun are turned around, other words are left alone."""
    assert turn_text(text, language) == turned


@pytest.mark.parametrize(
    ("zone", "crop", "action", "months"),
    [
        ("temperate_south", "tomato", "plant_out", (11, 12)),  # after Melbourne Cup day in Canberra
        ("mild_south", "tomato", "plant_out", (10, 11, 12)),
        ("warm_south", "tomato", "plant_out", (9, 10)),
        ("warm_south", "broad_bean", "sow_outdoors", (4, 5, 6, 7)),  # as Green Adelaide says
        ("warm_south", "pea", "sow_outdoors", (4, 5, 6, 7, 8)),
        ("subtropical_south", "tomato", "plant_out", (2, 3, 8, 9)),  # before and after the wet summer
        ("subtropical_south", "pea", "sow_outdoors", (3, 4, 5, 6, 7)),
        ("tropical_south", "tomato", "plant_out", (3, 4, 5, 6, 7)),  # the dry season
        ("mild_south", "garlic", "plant_out", (4, 5, 8, 9)),
    ],
)
def test_calendar(zone, crop, action, months) -> None:
    """The months that gardeners in Australia and South Africa use."""
    assert DATABASES[zone].get(crop).months(action) == months


def test_half_a_year_later() -> None:
    """Where there is no calendar for the south itself, every plant is exactly half a year later."""
    for crop in DATABASES["temperate"].all_crops:
        south = DATABASES["temperate_south"].get(crop.id)
        for action in ACTIONS:
            assert south.months(action) == turn_months(crop.months(action), "temperate_south"), crop.id


def test_seasons() -> None:
    """No advice on sowing or feeding in the southern winter, and all of it in December."""
    assert sow_season("temperate_south") == (1, 2, 3, 9, 10, 11, 12)
    assert feed_season("temperate_south") == (1, 2, 3, 10, 11, 12)
    assert not {6, 7} & set(sow_season("mild_south"))
    assert 12 not in frost_season("warm_south") and 7 in frost_season("warm_south")
    assert water_season("mild_south") == tuple(range(1, 13))
    assert season_start("mild_south") == 7 and season_start("warm_south") == 2
    assert review_months("temperate_south") == (4, 5) and review_months("warm_south") == (12, 1)
    assert pest_months([5, 6], "mild_south") == [11, 12]
    assert default_year(date(2026, 12, 27), 7) == 2026  # the season that began in July is in full swing
    assert Jobs.load().season("spring", "temperate_south") == [10, 11]
    assert set(DESCRIPTIONS) == set(ZONES)
    assert all("southern hemisphere" in DESCRIPTIONS[zone] for zone in SOUTHERN_ZONES)


def test_glass() -> None:
    """A greenhouse gives a month extra in the spring and autumn of the south."""
    for north, south in (("temperate", "temperate_south"), ("mild", "mild_south")):
        for location in ("greenhouse", "cold_frame"):
            for name in ("tomato", "lettuce", "carrot"):
                crops = [DATABASES[zone].get(name) for zone in (north, south)]
                one, other = (
                    place_months({a: crop.months(a) for a in ACTIONS}, crop.min_temp_c, location, zone)
                    for crop, zone in zip(crops, (north, south), strict=True)
                )
                assert other == {action: list(turn_months(own, south)) for action, own in one.items()}


@pytest.mark.parametrize("language", LANGUAGES)
def test_tips(language: str) -> None:
    """The tips of January are those of July in Europe."""
    tips = Tips.load(language=language)
    for month in range(1, 13):
        assert len(tips.for_month(month, language, "temperate_south")) == len(tips.for_month((month + 5) % 12 + 1, language))
    november = " ".join(tips.for_month(11, language, "temperate_south"))
    assert re.search("mid-November|15 november|mi-novembre|Mitte November|metà novembre", november)
    assert "IJsheiligen" not in november
    south = CropDatabase.load(zone="temperate_south", language=language)
    for crop in south.all_crops:
        text = " ".join(crop.tips.get(key, {}).get(language, "") for key in ("care", "expert"))
        assert not re.search(r"\b(south wall|zuidmuur|plein sud|Südwand|muro (?:caldo )?a sud)\b", text), crop.id


def test_example_garden() -> None:
    """High plants stand on the south side there."""
    garden = next(e for e in load_examples(DATABASES["mild"], "en").values() if "north" in e.tip["en"])
    assert "to the south" in describe(garden, 11, "en", "mild_south")["tip"]
    assert "to the north" in describe(garden, 5, "en", "mild")["tip"]


def test_pests() -> None:
    """Pests that never reached the south are left out, and those of the south are only shown there."""
    north, south = set(Pests.load().ids), set(Pests.load(zone="mild_south").ids)
    assert south - north == {"fruit_fly", "bollworm", "leaf_ladybird", "cutworm"}
    assert {"carrot_fly", "colorado_beetle", "leek_moth"} <= north - south
    assert {"aphids", "slugs", "blight"} <= north & south
    assert Pests.load(zone="temperate_south").get("fruit_fly")["months"] == [1, 2, 3, 4, 10, 11, 12]


def test_frost_dates() -> None:
    """The last frost of spring comes after the first one of autumn, in the same year."""
    start = date(2020, 1, 1)
    frost = {(5, 20), (6, 15), (9, 10)}
    days = {}
    for n in range((date(2026, 12, 26) - start).days + 1):
        day = start + timedelta(days=n)
        days[day] = (15.0, -1.0 if (day.month, day.day) in frost else 5.0, 0.0)
    year = summarize(days, date(2026, 12, 27), south=True)["years"][0]
    assert (year["first_frost"], year["last_frost"]) == ("2026-05-20", "2026-09-10")
    assert year["usual_last_frost"] == "2026-09-10"


async def test_garden_in_melbourne(hass: HomeAssistant, entry) -> None:
    """In Melbourne tomatoes are planted out in November, and nothing is sown outside in June."""
    data = {**entry.data, CONF_LATITUDE: -37.8, CONF_LONGITUDE: 144.96}
    hass.config_entries.async_update_entry(entry, data=data)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.services.async_call(
        "moestuin", "add_plant", {"crop": "Tomaat"}, blocking=True
    )
    garden = entry.runtime_data.garden
    plant = garden.plants[0]
    assert garden.zone == plant.climate == "mild_south"
    assert hass.states.get("sensor.harvestino_crop_database").attributes["climate"] == "mild_south"
    assert hass.states.get("sensor.harvestino_year_plan").attributes["season_start"] == 7
    assert plant.in_season(date(2026, 12, 25)) and not plant.in_season(date(2027, 7, 15))
    months = {
        month["month"]: {job["job"] for job in month["jobs"]}
        for month in activities(hass, entry.runtime_data, date(2027, 7, 1), "en")["months"]
    }
    assert "plant_out" in months[10] and "plant_out" not in months[5]
