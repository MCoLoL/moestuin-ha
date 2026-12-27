"""Tests for the pests and diseases per month, their prevention and the plants that help."""

from datetime import date
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.core import HomeAssistant

from custom_components.moestuin.climate import ZONES
from custom_components.moestuin.const import DOMAIN, LANGUAGES
from custom_components.moestuin.crops import CropDatabase
from custom_components.moestuin.pests import Pests, helpers, pest_calendar, pest_focus

DATA = Path(__file__).parent.parent / "custom_components" / "moestuin" / "data" / "pests.json"
ITEMS = json.loads(DATA.read_text(encoding="utf-8"))["pests"]
MAY = date(2027, 5, 15)


@pytest.fixture(autouse=True)
def no_photos():
    """Skip the photo lookup."""
    with patch("custom_components.moestuin.data.async_find_photo", AsyncMock(return_value=(None, None))):
        yield


async def add(hass: HomeAssistant, *crops: str) -> None:
    """Add plants to the garden."""
    for crop in crops:
        await hass.services.async_call(DOMAIN, "add_plant", {"crop": crop}, blocking=True)


def names(group: dict) -> list[str]:
    """Return the helping plants of one tip."""
    return [plant["crop_id"] for plant in group["plants"]]


def test_data() -> None:
    """Every pest can be prevented, and all plants in the list exist."""
    crops = CropDatabase.load()
    for item in ITEMS:
        assert item["prevent"]["nl"] and len(item["prevent"]["nl"]) == len(item["prevent"]["en"]), item["id"]
        ids = {crop_id for crop_id in item["crops"] if crop_id != "*"}
        ids |= {crop_id for helper in item["helpers"] for crop_id in helper["plants"]}
        assert not [crop_id for crop_id in ids if crops.get(crop_id) is None], item["id"]
        assert all(helper["proof"] in ("tested", "tradition") for helper in item["helpers"])


@pytest.mark.parametrize("language", ["fr", "de", "it"])
def test_translated(language: str) -> None:
    """Prevention and helping plants are translated."""
    pests = Pests.load(language=language)
    for item in map(pests.get, pests.ids):
        assert not set(item["prevent"][language]) & set(item["prevent"]["en"]), item["id"]
        assert all(helper["text"][language] != helper["text"]["en"] for helper in item["helpers"])


@pytest.mark.parametrize("language", LANGUAGES)
async def test_months(hass: HomeAssistant, entry, language: str) -> None:
    """Twelve months from now, each with the pests of the plants that stand outside then."""
    await add(hass, "Broccoli", "Tomaat")
    result = pest_calendar(entry.runtime_data, MAY, language)
    months = result["months"]
    assert [m["month"] for m in months] == [5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4]
    assert months[-1]["year"] == 2028
    now = {item["id"]: item for item in months[0]["active"]}
    assert now["cabbage_root_fly"]["plants"] == ["Broccoli"]
    assert "8" in result["pests"]["cabbage_root_fly"]["prevent"][0]  # the size of the collar
    assert "blight" not in now
    assert "blight" in {item["id"] for item in months[0]["upcoming"]}
    assert "blight" in {item["id"] for item in months[1]["active"]}
    # Nothing to warn for in winter.
    for month in months:
        if month["month"] in (12, 1, 2):
            assert not month["active"], month


async def test_empty_garden(hass: HomeAssistant, entry) -> None:
    """Without plants there is nothing to warn for."""
    result = pest_calendar(entry.runtime_data, MAY, "nl")
    assert not any(month["active"] or month["upcoming"] for month in result["months"])
    assert pest_focus(entry.runtime_data, MAY) is None


async def test_helpers(hass: HomeAssistant, entry) -> None:
    """Helping plants say when they can go outside and whether they are in the garden."""
    await add(hass, "Tomaat", "Basilicum")
    data = entry.runtime_data
    whitefly = {m["month"]: e for m in pest_calendar(data, MAY, "nl")["months"] for e in m["active"] if e["id"] == "whitefly"}
    marigold = whitefly[5]["helpers"][0]["plants"][0]
    assert marigold["name"] == "Laag afrikaantje" and marigold["now"] and not marigold["in_garden"]
    assert not whitefly[8]["helpers"][0]["plants"][0]["now"]  # too late to plant
    assert whitefly[5]["helpers"][1]["plants"][0]["in_garden"]


def test_bad_neighbours_do_not_help() -> None:
    """Garlic is not suggested for beans, but it is for cabbages."""
    crops = CropDatabase.load()
    pests = Pests.load()

    def suggested(pest: str, *affected: str) -> set[str]:
        return {i for group in helpers(pests.get(pest), affected, 5, crops, set(), "nl") for i in names(group)}

    assert "garlic" not in suggested("aphids", "green_bean")
    assert "garlic" in suggested("aphids", "green_bean", "tomato")
    assert "garlic" in suggested("cabbage_root_fly", "broccoli")
    assert "celery" in suggested("cabbage_root_fly", "celery", "broccoli")


@pytest.mark.parametrize("zone", ZONES)
def test_every_climate(zone: str) -> None:
    """In every climate the helping plants can be planted some time."""
    crops, pests = CropDatabase.load(zone=zone), Pests.load(zone=zone)
    for item in map(pests.get, pests.ids):
        assert item["months"]
        for group in helpers(item, ["x"], 5, crops, set(), "en"):
            assert all(plant["months"] for plant in group["plants"]), item["id"]


async def test_planned_crops(hass: HomeAssistant, entry) -> None:
    """Crops of the year plan count once they are planted, and not when they were skipped."""
    from custom_components.moestuin.year_plan import Block, YearPlan

    def block(ident: str, crop: str, start: int) -> Block:
        return Block(id=ident, crop_id=crop, count=4, bed_id=None, ground_action="plant_out", ground_month=start,
                     end_month=10, harvest_from=9)

    plan = YearPlan.from_dict({"year": 2027, "persons": 2, "wishes": [], "blocks": []})
    plan.blocks = [block("a", "leek", 7), block("b", "broccoli", 4)]
    with patch.object(entry.runtime_data.year_plans, "current", return_value=plan):
        months = pest_calendar(entry.runtime_data, MAY, "nl")["months"]
    found = {m["month"]: {e["id"] for e in m["active"]} for m in months}
    assert "leek_moth" not in found[6] and "leek_moth" in found[7]
    assert not any("cabbage_root_fly" in ids for ids in found.values())


async def test_weekly_focus(hass: HomeAssistant, entry) -> None:
    """A pest that has just arrived is named first, and another one each week."""
    await add(hass, "Wortel", "Broccoli")
    first = pest_focus(entry.runtime_data, date(2027, 5, 1))
    second = pest_focus(entry.runtime_data, date(2027, 5, 8))
    assert first[0]["months"][0] == 5 and first[0]["id"] != second[0]["id"]
    assert pest_focus(entry.runtime_data, date(2026, 12, 26)) is None


async def test_websocket(hass: HomeAssistant, hass_ws_client, entry) -> None:
    """The dashboard card gets the calendar."""
    await add(hass, "Wortel")
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "moestuin/pests", "language": "nl"})
    answer = await client.receive_json()
    assert answer["success"] and answer["result"]["pests"]["carrot_fly"]["name"] == "Wortelvlieg"


async def test_weekly_message(hass: HomeAssistant, entry) -> None:
    """The Saturday overview has one line about a pest."""
    from datetime import datetime

    from custom_components.moestuin.weekly import weekly_message

    await add(hass, "Broccoli")
    lines = [line for line in weekly_message(entry.runtime_data, datetime(2027, 5, 15, 8)).splitlines() if "Let op:" in line]
    assert len(lines) == 1 and "(Broccoli)" in lines[0]
