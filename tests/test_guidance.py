"""Tests for the step by step guide."""

from datetime import date
import json
from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.core import HomeAssistant

from custom_components.moestuin.climate import ZONES
from custom_components.moestuin.const import ACTIONS, DOMAIN, LANGUAGES
from custom_components.moestuin.crops import CropDatabase
from custom_components.moestuin.garden import GardenPlant
from custom_components.moestuin.guidance import Guide, guidance, plant_guidance
from custom_components.moestuin.steps import Steps

MAY = date(2027, 5, 15)
CHRISTMAS = date(2027, 12, 25)
STEPS = Steps.load()


@pytest.fixture(autouse=True)
def no_photos():
    """Skip the photo lookup for the plants in these tests."""
    with patch("custom_components.moestuin.data.async_find_photo", AsyncMock(return_value=(None, None))):
        yield


async def add(hass: HomeAssistant, crop: str, day: str | None = None, action: str | None = None, **data) -> str:
    """Add a plant to the garden and return its id."""
    if day:
        data |= {"planted_on": day, "action": action}
    result = await hass.services.async_call(
        DOMAIN, "add_plant", {"crop": crop, **data}, blocking=True, return_response=True
    )
    return result["uid"]


async def log(hass: HomeAssistant, uid: str, action: str, day: str, **data) -> None:
    """Record something in the diary."""
    await hass.services.async_call(
        DOMAIN, "log_action", {"plant": uid, "action": action, "date": day, **data}, blocking=True
    )


def look(entry, uid: str, today: date = MAY, language: str = "en") -> dict:
    """Return the guide of one plant."""
    data = entry.runtime_data
    return plant_guidance(data, data.garden.get(uid), today, language)


def states(result: dict, route: int = 0) -> dict[str, str]:
    """Return the state of every step."""
    return {step["id"]: step["state"] for step in result["routes"][route]["steps"]}


def step_of(result: dict, step_id: str) -> dict:
    """Return one step."""
    return next(step for step in result["routes"][0]["steps"] if step["id"] == step_id)


def test_texts_are_complete() -> None:
    """Every text is there in every language, with the same numbers to fill in."""

    def texts(value):
        if isinstance(value, dict):
            if "en" in value:
                yield value
            else:
                for item in value.values():
                    yield from texts(item)
        elif isinstance(value, list):
            for item in value:
                yield from texts(item)

    found = list(texts([STEPS.steps, STEPS.weekly, STEPS.special, STEPS.signs]))
    assert len(found) > 100
    for text in found:
        assert set(text) == set(LANGUAGES)
        numbers = {language: sorted(part.split("}")[0] for part in value.split("{")[1:]) for language, value in text.items()}
        assert all(value == numbers["en"] for value in numbers.values()), text


def test_data_fits_the_crops() -> None:
    """The sowing data is about crops that exist, and there for every crop of the main list that is sown."""
    crops = CropDatabase.load()
    ids = {crop.id for crop in crops.all_crops}
    assert set(STEPS.seed) | set(STEPS.sign_of) | set(STEPS.plant_depth) | STEPS.big_seed | STEPS.own_depth <= ids
    assert set(STEPS.sign_of.values()) <= set(STEPS.signs)
    for crop in crops.crops:
        if crop.months("sow_indoors") or crop.months("sow_outdoors"):
            assert crop.id in STEPS.seed, crop.id
    assert all(0 <= depth <= 6 and 0 < first < last for depth, first, last in STEPS.seed.values())


@pytest.mark.parametrize("zone", ZONES)
async def test_every_plant_in_every_climate(hass: HomeAssistant, entry, zone: str) -> None:
    """All plants have steps in a sensible order, and no text with an empty place in it."""
    data = entry.runtime_data
    data.crops = CropDatabase.load(zone=zone)
    data.garden.zone = zone
    for crop in data.crops.all_crops:
        plant = GardenPlant.from_crop(crop, "en")
        data.garden._keep(plant)
        for today in (MAY, CHRISTMAS):
            result = plant_guidance(data, plant, today, "en")
            assert bool(result["routes"]) == any(crop.months(action) for action in ACTIONS), crop.id
            for route in result["routes"]:
                assert route["steps"][0]["state"] in ("now", "later", "passed"), crop.id
                assert route["current"], crop.id
                assert len({step["id"] for step in route["steps"]}) == len(route["steps"]), crop.id
                text = json.dumps(route)
                assert "None" not in text and "{spacing}" not in text, crop.id


async def test_from_seed_to_harvest(hass: HomeAssistant, entry) -> None:
    """A tomato that is sown indoors goes through all steps, one by one."""
    uid = await add(hass, "tomato", "2027-03-20", "sow_indoors")
    result = look(entry, uid, date(2027, 3, 25))
    assert result["routes"][0]["id"] == "indoors" and len(result["routes"]) == 1
    assert result["routes"][0]["current"] == "emerged"
    assert [item["id"] for item in result["weekly"]] == ["seedlings"]

    await log(hass, uid, "care", "2027-03-29", job="emerged")
    result = look(entry, uid, date(2027, 4, 6))
    assert states(result)["emerged"] == "done"
    assert result["routes"][0]["current"] == "prick_out"

    await log(hass, uid, "prick_out", "2027-04-06")
    await log(hass, uid, "care", "2027-04-20", job="prepare")
    assert look(entry, uid, date(2027, 4, 24))["routes"][0]["current"] == "harden"

    await log(hass, uid, "plant_out", "2027-05-10")
    result = look(entry, uid)
    assert states(result)["harden"] == "passed"  # never ticked off, but clearly behind us
    assert result["routes"][0]["current"] == "support"

    assert look(entry, uid, date(2027, 8, 1))["routes"][0]["current"] == "harvest"
    await log(hass, uid, "harvest", "2027-08-01")
    assert states(look(entry, uid, date(2027, 9, 1)))["harvest"] == "now"  # there is more to come
    assert look(entry, uid, date(2027, 11, 20))["routes"][0]["current"] == "finish"


async def test_answer_to_a_growth_question_counts(hass: HomeAssistant, entry) -> None:
    """Who answered that it is coming up is not asked again."""
    uid = await add(hass, "carrot", "2027-05-01", "sow_outdoors")
    plant = entry.runtime_data.garden.get(uid)
    assert states(look(entry, uid))["emerged"] == "now"
    plant.log.append({"id": "x", "date": "2027-05-14", "action": "checkup", "question": "sprouted", "answer": "bad"})
    assert states(look(entry, uid))["emerged"] == "now"
    plant.log[-1]["answer"] = "good"
    assert states(look(entry, uid))["emerged"] == "done"


async def test_ways_to_start(hass: HomeAssistant, entry) -> None:
    """Before it is sown you can choose, and what fits this time of the year comes first."""
    uid = await add(hass, "tomato")
    assert [route["id"] for route in look(entry, uid)["routes"]] == ["young_plant", "indoors"]
    assert [route["id"] for route in look(entry, uid, CHRISTMAS)["routes"]] == ["indoors", "young_plant"]
    potato = look(entry, await add(hass, "potato"), CHRISTMAS)
    assert [route["id"] for route in potato["routes"]] == ["set_out"]
    assert potato["routes"][0]["current"] == "chit"
    assert look(entry, await add(hass, "alfalfa"))["routes"][0]["id"] == "tray"


async def test_only_advice_in_season(hass: HomeAssistant, entry) -> None:
    """At Christmas nobody is told to sow, water or feed."""
    for crop in ("tomato", "lettuce", "carrot", "garlic", "strawberry"):
        await add(hass, crop)
    planted = await add(hass, "rhubarb", "2025-04-20", "plant_out")
    for plant in guidance(entry.runtime_data, CHRISTMAS, "en"):
        assert plant["step"]["state"] == "later", plant["name"]
    assert look(entry, planted, CHRISTMAS)["weekly"] == []


async def test_seedlings_that_never_went_out(hass: HomeAssistant, entry) -> None:
    """After a missed season the plant starts again in spring."""
    uid = await add(hass, "tomato", "2027-03-20", "sow_indoors")
    result = look(entry, uid, CHRISTMAS)
    assert result["started"] is False
    assert (result["step"]["id"], result["step"]["from"]) == ("sow_indoors", "2028-03-01")


async def test_perennial_comes_back(hass: HomeAssistant, entry) -> None:
    """Rhubarb is harvested every year and is never cleared up."""
    uid = await add(hass, "rhubarb", "2025-04-20", "plant_out")
    result = look(entry, uid)
    assert states(result)["harvest"] == "now"
    assert "finish" not in states(result)
    assert step_of(look(entry, uid, CHRISTMAS), "harvest")["from"] == "2028-04-01"
    young = await add(hass, "apple", "2027-04-01", "plant_out")
    assert step_of(look(entry, young), "harvest")["from"].startswith("2028")


async def test_how_fits_the_plant_and_the_place(hass: HomeAssistant, entry) -> None:
    """The instructions have the numbers of the crop and fit the place it stands in."""
    await hass.services.async_call(DOMAIN, "save_bed", {"name": "Pots", "location": "pot"}, blocking=True)
    await hass.services.async_call(DOMAIN, "save_bed", {"name": "Glass", "location": "greenhouse"}, blocking=True)
    lettuce = look(entry, await add(hass, "lettuce"), language="nl")
    assert any("0,5 cm diep" in line for line in step_of(lettuce, "sow_outdoors")["how"])
    pot = look(entry, await add(hass, "lettuce", bed="Pots"))
    assert any("holes in the bottom" in line for line in step_of(pot, "prepare")["how"])
    assert not any("rows" in line for line in step_of(pot, "sow_outdoors")["how"])
    glass = look(entry, await add(hass, "tomato", "2027-03-20", "sow_indoors", bed="Glass"))
    assert "harden" not in states(glass)
    assert not any("night frost" in line for line in step_of(glass, "plant_out")["how"])


async def test_weekly_jobs(hass: HomeAssistant, entry) -> None:
    """In summer there is water and feed; a job that was just done is gone for a week."""
    uid = await add(hass, "tomato", "2027-05-10", "plant_out")
    today = date(2027, 6, 20)
    weekly = {item["id"]: item for item in look(entry, uid, today)["weekly"]}
    assert set(weekly) == {"water", "fertilize", "side_shoots", "weed"}
    assert weekly["fertilize"]["due"] and weekly["fertilize"]["action"] == "fertilize"
    assert "25 litres" in weekly["water"]["text"]
    await log(hass, uid, "care", "2027-06-19", job="side_shoots")
    await log(hass, uid, "fertilize", "2027-06-19")
    weekly = {item["id"]: item for item in look(entry, uid, today)["weekly"]}
    assert "side_shoots" not in weekly
    assert weekly["fertilize"]["due"] is False and weekly["fertilize"]["date"] == "2027-07-03"


async def test_undo(hass: HomeAssistant, entry) -> None:
    """Undoing the sowing makes it a plant that still has to start, also after a restart."""
    uid = await add(hass, "carrot")
    await log(hass, uid, "sow_outdoors", "2027-05-14")
    entry_id = step_of(look(entry, uid), "sow_outdoors")["entry_id"]
    await hass.services.async_call(DOMAIN, "remove_log_entry", {"plant": uid, "entry_id": entry_id}, blocking=True)
    plant = entry.runtime_data.garden.get(uid)
    assert plant.planted_on is None
    plant.ensure_log()
    assert look(entry, uid)["started"] is False


async def test_plant_without_calendar(hass: HomeAssistant, entry) -> None:
    """A plant that was typed in by hand has no steps."""
    data = entry.runtime_data
    plant = GardenPlant(uid="x", name="Mystery", source="manual")
    await data.garden.async_add(plant)
    result = look(entry, "x")
    assert result["step"] is None and result["routes"] == [] and result["weekly"] == []


async def test_websocket(hass: HomeAssistant, hass_ws_client, entry) -> None:
    """The screens can ask for all plants and for one plant."""
    uid = await add(hass, "carrot", "2027-05-01", "sow_outdoors")
    client = await hass_ws_client()
    await client.send_json_auto_id({"type": "moestuin/guidance", "language": "de"})
    plants = (await client.receive_json())["result"]["plants"]
    assert plants[0]["step"]["title"] == "Warten, bis es keimt"
    await client.send_json_auto_id({"type": "moestuin/guidance", "plant": uid, "language": "fr"})
    result = (await client.receive_json())["result"]
    assert result["routes"][0]["steps"][0]["title"] == "Préparer l'emplacement"
    await client.send_json_auto_id({"type": "moestuin/guidance", "plant": "gone"})
    assert (await client.receive_json())["error"]["code"] == "not_found"


async def test_young_plant_guide_state(hass: HomeAssistant, entry) -> None:
    """You can't harvest what was never planted."""
    uid = await add(hass, "strawberry")
    guide = Guide(entry.runtime_data, entry.runtime_data.garden.get(uid), date(2027, 6, 15))
    assert {step.id: step.state for step in guide.steps("young_plant")}["harvest"] == "later"
