"""Tests for the harvest forecast from warmth."""

from datetime import date, timedelta
import math
import re

import pytest

from custom_components.moestuin.activities import activities
from custom_components.moestuin.const import DOMAIN
from custom_components.moestuin.crops import CropDatabase
from custom_components.moestuin.garden import GardenPlant
from custom_components.moestuin.harvest_forecast import _Weather, forecast_plant, warmth
from custom_components.moestuin.history import ARCHIVE_URL, FORECAST_URL
from custom_components.moestuin.weekly import _ready_to_harvest

TODAY = date(2027, 5, 15)
CROPS = CropDatabase.load()


def temperatures(day: date, extra: float = 0) -> tuple[float, float, float]:
    """A Dutch year: coldest in January, warmest in July; no two years are the same."""
    mean = 10.5 - 7.7 * math.cos(2 * math.pi * (day.timetuple().tm_yday - 20) / 365) + day.year % 3 - 1 + extra
    return (round(mean + 5, 1), round(mean - 4, 1), 0.0)


def weather(today: date = TODAY, this_year: float = 0) -> _Weather:
    """Ten years of weather up to yesterday; this year can be warmer or colder."""
    first = date(today.year - 10, 1, 1)
    days = [first + timedelta(days=n) for n in range((today - first).days)]
    return _Weather({d: temperatures(d, this_year if d.year == today.year else 0) for d in days}, {}, today)


def plant(name: str, action: str, day: date) -> GardenPlant:
    """A plant from the list with one entry in its diary."""
    variety = CROPS.variety(name)
    crop = CROPS.get(variety.crop_id if variety else name)
    result = GardenPlant.from_crop(crop, "nl", variety)
    result.add_log(action, day)
    return result


def forecast(name: str, action: str, day: date, location: str = "open", today: date = TODAY, this_year: float = 0):
    """The forecast of one plant."""
    return forecast_plant(CROPS, plant(name, action, day), location, weather(today, this_year), today)


def test_warmth_of_a_day() -> None:
    """Only warmth between the minimum of the crop and 30 degrees counts."""
    assert warmth(20, 10, 10) == 5
    assert warmth(8, 2, 10) == 0
    assert warmth(14, 2, 10) == 2
    assert warmth(38, 20, 10) == 15


@pytest.mark.parametrize(
    ("crop", "action", "month", "expected"),
    [
        ("radish", "sow_outdoors", 5, (6,)),
        ("carrot", "sow_outdoors", 4, (7, 8)),
        ("lettuce", "sow_outdoors", 4, (6, 7)),
        ("potato", "set_out", 4, (7, 8)),
        ("tomato", "plant_out", 5, (7, 8)),
        ("pumpkin", "plant_out", 5, (8, 9)),
        ("leek", "plant_out", 6, (9, 10)),
        ("parsnip", "sow_outdoors", 4, (9, 10)),
    ],
)
def test_usual_season(crop: str, action: str, month: int, expected: tuple[int, ...]) -> None:
    """In a normal year the forecast agrees with what gardeners know."""
    found = forecast(crop, action, date(2027, month, 15), today=date(2027, month, 16))
    assert found.likely.month in expected
    assert found.earliest <= found.likely <= found.latest
    assert not found.too_late


def test_follows_the_warmth() -> None:
    """A warm spring brings the harvest forward and a greenhouse too; sowing later puts it off."""
    start = date(2027, 4, 1)
    usual = forecast("lettuce", "sow_outdoors", start)
    warm = forecast("lettuce", "sow_outdoors", start, this_year=4)
    cold = forecast("lettuce", "sow_outdoors", start, this_year=-4)
    assert warm.likely < usual.likely < cold.likely
    assert warm.progress > usual.progress > cold.progress
    assert forecast("lettuce", "sow_outdoors", start, "greenhouse").likely < usual.likely
    assert forecast("lettuce", "sow_outdoors", date(2027, 5, 1)).likely > usual.likely


def test_varieties() -> None:
    """An early potato is ready before a late one."""
    days = {v.id: v.details.get("days_to_harvest") for v in CROPS.varieties if v.crop_id == "potato"}
    early, late = min(days, key=days.get), max(days, key=days.get)
    start = date(2027, 4, 15)
    assert forecast(early, "set_out", start).likely + timedelta(days=20) < forecast(late, "set_out", start).likely


def test_still_inside() -> None:
    """A plant that is still inside counts from the usual day to plant it out."""
    found = forecast("tomato", "sow_indoors", date(2027, 4, 20))
    assert found.plant_out == date(2027, 6, 19)
    assert found.progress == 0
    assert found.likely > date(2027, 8, 1)
    # Parsley is planted out in April and May: a little later is fine, next year is not.
    assert forecast("parsley", "sow_indoors", date(2027, 4, 5)).plant_out == date(2027, 6, 4)
    # In December nobody plants out what was sown in April.
    assert forecast("courgette", "sow_indoors", date(2027, 4, 20), today=date(2027, 12, 25)) is None


def test_not_ripe_this_season() -> None:
    """Tomatoes planted in August do not ripen outside, and lettuce sown in autumn does not survive."""
    day = date(2027, 8, 10)
    found = forecast("tomato", "plant_out", day, today=day)
    assert found.too_late
    assert found.likely is None
    autumn = date(2027, 10, 1)
    assert forecast("lettuce", "sow_outdoors", autumn, today=autumn).too_late


def test_no_forecast() -> None:
    """Nothing is promised where warmth does not tell."""
    start = date(2027, 4, 1)
    assert forecast("garlic", "set_out", date(2026, 10, 15)) is None
    assert forecast("strawberry", "plant_out", start) is None
    assert forecast("phacelia", "sow_outdoors", start) is None
    assert forecast("lettuce", "sow_outdoors", date(2025, 4, 1)) is None  # long ago
    assert forecast("lettuce", "sow_outdoors", date(2027, 6, 1)) is None  # planned
    picked = plant("lettuce", "sow_outdoors", start)
    picked.add_log("harvest", TODAY)
    assert forecast_plant(CROPS, picked, "open", weather(), TODAY) is None


@pytest.mark.parametrize("zone", ["temperate", "continental", "cool", "nordic", "mild", "warm", "tropical"])
def test_every_crop_in_every_climate(zone: str) -> None:
    """Every crop can be worked out, and never far from its harvest months."""
    crops = CropDatabase.load(zone=zone)
    past = weather()
    for crop in crops.crops:
        for action in ("sow_outdoors", "plant_out"):
            if not crop.months(action):
                continue
            grown = GardenPlant.from_crop(crop, "nl")
            grown.add_log(action, date(2027, 4, 20))
            found = forecast_plant(crops, grown, "open", past, TODAY)
            if found and not found.too_late:
                near = {(found.likely + timedelta(days=n)).month for n in range(-45, 61)}
                assert near & set(crop.harvest), crop.id


# ---------- in Home Assistant ----------


def answer(first: date, last: date) -> dict:
    """An Open-Meteo answer."""
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    rows = [temperatures(day) for day in days]
    return {
        "daily": {
            "time": [day.isoformat() for day in days],
            "temperature_2m_max": [row[0] for row in rows],
            "temperature_2m_min": [row[1] for row in rows],
            "precipitation_sum": [row[2] for row in rows],
        }
    }


@pytest.fixture
def open_meteo(aioclient_mock):
    """The weather of the past ten years."""
    aioclient_mock.get(re.compile(re.escape(ARCHIVE_URL)), json=answer(date(2017, 1, 1), date(2027, 5, 14)))
    aioclient_mock.get(re.compile(re.escape(FORECAST_URL)), json=answer(date(2027, 5, 1), TODAY))
    return aioclient_mock


def calls(mock) -> int:
    """How often Open-Meteo was asked."""
    return sum("open-meteo" in str(call[1]) for call in mock.mock_calls)


async def ask(client) -> dict:
    """Ask for the forecast like the card does."""
    await client.send_json_auto_id({"type": "moestuin/harvest_forecast"})
    return await client.receive_json()


async def test_websocket(hass, entry, open_meteo, hass_ws_client) -> None:
    """The weather is fetched once, and only when there is something to forecast."""
    client = await hass_ws_client(hass)
    assert (await ask(client))["result"] == {"plants": {}}
    assert calls(open_meteo) == 0

    await hass.services.async_call(
        DOMAIN, "add_plant", {"crop": "lettuce", "planted_on": "2027-04-01", "action": "sow_outdoors"}, blocking=True
    )
    data = entry.runtime_data
    uid = data.garden.plants[0].uid
    # The activities do not fetch anything by themselves.
    await client.send_json_auto_id({"type": "moestuin/activities", "language": "nl"})
    assert (await client.receive_json())["success"]
    assert calls(open_meteo) == 0

    found = (await ask(client))["result"]["plants"][uid]
    assert "2027-06-01" < found["earliest"] < found["likely"] < found["latest"] < "2027-08-01"
    assert found["too_late"] is False
    assert calls(open_meteo) == 2

    # The activity calendar starts the harvest in the same month.
    months = activities(hass, data, TODAY, "nl")["months"]
    harvest = [m["month"] for m in months if any(j["job"] == "harvest" and j["plants"] for j in m["jobs"])]
    assert harvest[0] == date.fromisoformat(found["likely"]).month

    await hass.services.async_call(DOMAIN, "log_action", {"plant": uid, "action": "harvest"}, blocking=True)
    assert (await ask(client))["result"] == {"plants": {}}
    assert calls(open_meteo) == 2


async def test_without_weather(hass, entry, aioclient_mock, hass_ws_client) -> None:
    """Without past weather the card gets an error, and falls back on the usual number of days."""
    aioclient_mock.get(re.compile(re.escape(ARCHIVE_URL)), status=500)
    await hass.services.async_call(
        DOMAIN, "add_plant", {"crop": "lettuce", "planted_on": "2027-04-01", "action": "sow_outdoors"}, blocking=True
    )
    assert not (await ask(await hass_ws_client(hass)))["success"]


def test_weekend_overview() -> None:
    """The overview follows the forecast instead of the number of days."""
    lettuce = plant("lettuce", "sow_outdoors", date(2027, 4, 1))
    day = date(2027, 6, 5)  # 65 days after sowing
    assert _ready_to_harvest(lettuce, day, "open", None)
    found = forecast("lettuce", "sow_outdoors", date(2027, 4, 1))
    assert found.likely > day
    assert not _ready_to_harvest(lettuce, day, "open", found)
    assert _ready_to_harvest(lettuce, found.likely, "open", found)
