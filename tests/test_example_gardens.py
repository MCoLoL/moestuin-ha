"""Tests for the example gardens."""

import json
import re

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError

from custom_components.moestuin.climate import ZONES
from custom_components.moestuin.const import LANGUAGES, ROTATION_FAMILIES
from custom_components.moestuin.crops import CropDatabase
from custom_components.moestuin.example_gardens import Area, describe, load_examples
from custom_components.moestuin.locations import OPEN, POT
from custom_components.moestuin.setup_wizard import DATA_FILE as WIZARD_FILE

CROPS = CropDatabase.load()
EXAMPLES = load_examples(CROPS, "nl")
BEDS = [pytest.param(garden, bed, id=f"{garden.id}-{i}") for garden in EXAMPLES.values() for i, bed in enumerate(garden.beds)]


async def take_over(hass: HomeAssistant, garden: str, **data) -> dict:
    """Take over an example garden."""
    return await hass.services.async_call(
        "moestuin", "use_example_garden", {"garden": garden, **data}, blocking=True, return_response=True
    )


def overlap(a, b) -> bool:
    """Return whether two rectangles overlap."""
    return a.x < b.x + b.width and b.x < a.x + a.width and a.y < b.y + b.length and b.y < a.y + a.length


def test_all_crops_exist() -> None:
    """No crop is dropped because of a typing error."""
    raw = json.loads((WIZARD_FILE.parent / "example_gardens.json").read_text(encoding="utf-8"))["gardens"]
    for item in raw:
        assert [[p["crop"] for p in bed["plants"]] for bed in item["beds"]] == [
            [p.crop.id for p in bed.plants] for bed in EXAMPLES[item["id"]].beds
        ]


@pytest.mark.parametrize(("garden", "bed"), BEDS)
def test_beds(garden, bed) -> None:
    """Every plant has room, inside its bed and not on top of another; no bad neighbours."""
    for i, plant in enumerate(bed.plants):
        crop, area = plant.crop, plant.area
        assert area.x >= 0 and area.y >= 0, crop.id
        assert area.x + area.width <= bed.width and area.y + area.length <= bed.length, crop.id
        if bed.location != POT:
            assert min(area.width, area.length) >= crop.spacing_cm, crop.id
        for other in bed.plants[i + 1 :]:
            assert not overlap(area, other.area), (crop.id, other.crop.id)
            assert other.crop.id not in CROPS.enemies(crop.id), (crop.id, other.crop.id)
            assert crop.id not in CROPS.enemies(other.crop.id), (crop.id, other.crop.id)
        if garden.sun == "partial_shade":
            assert crop.sun != "full_sun", crop.id


@pytest.mark.parametrize("garden", EXAMPLES.values(), ids=EXAMPLES)
def test_garden(garden) -> None:
    """The beds don't overlap, and the crops suit the level and the pots."""
    for i, bed in enumerate(garden.beds):
        assert not any(overlap(bed, other) for other in garden.beds[i + 1 :])
    choices = {c: (level, pot) for items in json.loads(WIZARD_FILE.read_text()).values() for c, level, pot in items}
    for bed in garden.beds:
        for plant in bed.plants:
            level, pot = choices.get(plant.crop.id, (1, True))
            assert level <= garden.level + 1, plant.crop.id
            assert pot or bed.location != POT, plant.crop.id


def test_rotation() -> None:
    """In the garden with crop rotation, every plant family has one bed."""
    beds = [{p.crop.family for p in bed.plants} & ROTATION_FAMILIES for bed in EXAMPLES["family"].beds]
    for i, families in enumerate(beds):
        for other in beds[i + 1 :]:
            assert not families & other - {"asteraceae"}  # lettuce and marigolds fit in anywhere


def test_grid() -> None:
    """The rows run where most plants fit, and there is always room for one."""
    assert Area(0, 0, 120, 210).grid(35, 70) == (3, 3)
    assert Area(0, 0, 70, 240).grid(60, 90) == (1, 4)
    assert Area(0, 0, 40, 40).grid(60, 90) == (1, 1)


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("zone", ZONES)
def test_describe(language: str, zone: str) -> None:
    """Every climate and language gets complete gardens."""
    crops = CropDatabase.load(zone=zone, language=language)
    for garden in load_examples(crops, language).values():
        item = describe(garden, 12, language, zone)
        assert item["name"] and item["text"] and item["tip"]
        if language not in ("nl", "en"):
            assert item["text"] != garden.text["en"]
        names = [bed["name"] for bed in item["beds"]]
        assert len(set(names)) == len(names)
        for bed in item["beds"]:
            for plant in bed["plants"]:
                assert plant["columns"] * plant["rows"] >= 1
                assert 1 <= plant["start_month"] <= 12


def test_greenhouse_starts_earlier() -> None:
    """Under glass, the calendar of the greenhouse counts."""
    beds = describe(EXAMPLES["greenhouse"], 4, "nl")["beds"]
    tomato = next(p for p in beds[0]["plants"] if p["crop_id"] == "tomato")
    assert tomato["start_month"] == 4


def test_greenhouse_follows_the_climate() -> None:
    """In the far north, tomatoes wait until May, also in a greenhouse."""
    garden = load_examples(CropDatabase.load(zone="nordic"), "nl")["greenhouse"]
    months = {}
    for month in (4, 5):
        plants = describe(garden, month, "nl", "nordic")["beds"][0]["plants"]
        tomato = next(p for p in plants if p["crop_id"] == "tomato")
        months[month] = (tomato["start_action"], tomato["start_month"])
    assert months[4] != ("plant_out", 4)
    assert months[5] == ("plant_out", 5)


async def test_take_over(hass: HomeAssistant, entry) -> None:
    """An empty garden gets the beds, the plants without a date, and a fitting plan."""
    response = await take_over(hass, "family", leave_out=["leek"])
    garden = entry.runtime_data.garden
    assert [bed.name for bed in garden.beds] == ["Aardappelen", "Bonen en vruchtgewassen", "Kolen en sla", "Wortels en uien"]
    assert len(garden.plants) == len(response["plants"]) == 13
    assert "leek" not in {plant.crop_id for plant in garden.plants}
    assert all(plant.bed_id and not plant.log for plant in garden.plants)
    beds = {bed.id: bed for bed in garden.beds}
    for plant in garden.plants:
        bed, area = beds[plant.bed_id], plant.area
        assert area["x"] + area["width"] <= bed.width and area["y"] + area["length"] <= bed.length
    assert (garden.plan_width, garden.plan_length) == (730, 400)


async def test_take_over_next_to_own_beds(hass: HomeAssistant, entry) -> None:
    """What is already in the garden stays as it is; the new beds go below it."""
    await hass.services.async_call("moestuin", "save_bed", {"name": "Bed 1", "x": 100, "y": 20}, blocking=True)
    garden = entry.runtime_data.garden
    own = garden.beds[0].as_attributes()
    width = garden.plan_width
    await take_over(hass, "first_garden")
    assert garden.beds[0].as_attributes() == own
    assert [bed.name for bed in garden.beds] == ["Bed 1", "Bed 2", "Bed 3"]
    assert all(bed.y >= own["y"] + own["length"] + 50 for bed in garden.beds[1:])
    assert garden.plan_width == width
    assert garden.plan_length >= max(bed.y + bed.length for bed in garden.beds)


async def test_take_over_pots_and_greenhouse(hass: HomeAssistant, entry) -> None:
    """Pots and greenhouses keep their own rules."""
    await take_over(hass, "greenhouse")
    await take_over(hass, "balcony")
    assert [bed.location for bed in entry.runtime_data.garden.beds] == ["greenhouse"] + [POT] * 8


async def test_leave_everything_out(hass: HomeAssistant, entry) -> None:
    """A bed without plants is not made."""
    response = await take_over(hass, "herbs", leave_out=["mint"])
    assert len(response["beds"]) == 1
    assert entry.runtime_data.garden.beds[0].location == OPEN


async def test_unknown_garden(hass: HomeAssistant, entry) -> None:
    """An unknown garden gives a clear message."""
    with pytest.raises(ServiceValidationError):
        await take_over(hass, "castle")


async def test_websocket(hass: HomeAssistant, hass_ws_client, entry) -> None:
    """The card gets all gardens in its own language."""
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "moestuin/example_gardens", "language": "de"})
    gardens = (await client.receive_json())["result"]["gardens"]
    assert len(gardens) == len(EXAMPLES)
    assert gardens[0]["name"] == "Mein erster Garten"
    assert re.fullmatch(r"Beet \d", gardens[0]["beds"][0]["name"])
