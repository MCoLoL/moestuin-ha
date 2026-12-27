"""Asking how the plants are doing: after sowing, while growing and after severe weather."""

from datetime import UTC, date, datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.util import dt as dt_util

from custom_components.moestuin.checkups import checkups, plant_questions, weather_question
from custom_components.moestuin.const import CONF_NOTIFY_CHECKUPS, CONF_NOTIFY_SERVICE, CONF_NOTIFY_WEEKLY, DOMAIN
from custom_components.moestuin.garden import Garden
from custom_components.moestuin.notifications import build_messages

from .conftest import TODAY, WEATHER, make_forecast

DAY = TODAY.date()


@pytest.fixture(autouse=True)
def no_photos():
    """Skip the photo lookup."""
    with patch("custom_components.moestuin.data.async_find_photo", AsyncMock(return_value=(None, None))):
        yield


async def _log(hass: HomeAssistant, plant: str, action: str, days_ago: int, **extra) -> None:
    await hass.services.async_call(
        DOMAIN, "log_action",
        {"plant": plant, "action": action, "date": dt_util.now().date() - timedelta(days=days_ago), **extra}, blocking=True,
    )


async def _answer(hass: HomeAssistant, question: str, answer: str, **extra) -> str | None:
    reply = await hass.services.async_call(
        DOMAIN, "answer_checkup", {"question": question, "answer": answer, **extra}, blocking=True, return_response=True
    )
    return reply["advice"]


def _asked(entry) -> dict[str, str]:
    return {item["plant"].name: item["question"] for item in plant_questions(entry.runtime_data, dt_util.now().date())}


async def _weather(hass: HomeAssistant, state: str, **attributes) -> None:
    hass.states.async_set(WEATHER, state, {"temperature": 15, **attributes})
    await hass.async_block_till_done()


# ---------- growth ----------


async def test_questions_follow_the_diary(hass: HomeAssistant, entry) -> None:
    """Every plant gets the question that fits, and only once it can be answered."""
    await _log(hass, "Radijs", "sow_outdoors", 9)
    await _log(hass, "Wortel", "sow_outdoors", 9)  # carrots are slow
    await _log(hass, "Tomaat", "sow_indoors", 60)
    await _log(hass, "Tomaat", "plant_out", 11)
    await _log(hass, "Ui (plantui)", "set_out", 50)
    await _log(hass, "Peterselie", "sow_indoors", 100)  # too long ago to ask whether it came up
    await hass.services.async_call(DOMAIN, "add_plant", {"crop": "Prei"}, blocking=True)  # only a plan
    asked = _asked(entry)
    assert asked["Radijs"] == "sprouted"
    assert asked["Tomaat"] == "settled"
    assert [name for name, question in asked.items() if question == "growing"] == [
        name for name in asked if name not in ("Radijs", "Tomaat")
    ]
    assert not {"Wortel", "Peterselie", "Prei"} & set(asked)
    assert hass.states.get("sensor.harvestino_my_garden").attributes["open_checkups"] == len(asked)


async def test_not_up_yet(hass: HomeAssistant, entry, freezer) -> None:
    """Bad news brings advice and a new question a week later; good news ends it."""
    await _log(hass, "Sla", "sow_outdoors", 11)
    advice = await _answer(hass, "sprouted", "bad", plant="Sla", notes="Merel gezien")
    assert "vochtig" in advice and "opnieuw zaaien" in advice
    plant = entry.runtime_data.garden.find("Sla")
    assert plant.log[-1]["action"] == "checkup"
    assert plant.log[-1]["note"] == "Nog niet opgekomen. Merel gezien"
    assert _asked(entry) == {}
    freezer.move_to(TODAY + timedelta(days=7))
    assert _asked(entry) == {"Sla": "sprouted"}
    assert await _answer(hass, "sprouted", "good", plant="Sla") is None
    assert _asked(entry) == {}


async def test_thinned_plants_have_come_up(hass: HomeAssistant, entry) -> None:
    """No question about something the diary already answers."""
    await _log(hass, "Radijs", "sow_outdoors", 12)
    await _log(hass, "Radijs", "thin", 1)
    await _log(hass, "Sla", "sow_outdoors", 12)
    entry.runtime_data.garden.find("Sla").add_log("care", DAY, job="emerged")
    assert _asked(entry) == {}


async def test_growth_comes_back(hass: HomeAssistant, entry, freezer) -> None:
    """The growth is asked every six weeks in the season, and never in winter."""
    await _log(hass, "Aardbei", "plant_out", 700)
    assert _asked(entry) == {"Aardbei": "growing"}
    assert "vochtig" in await _answer(hass, "growing", "partly", plant="Aardbei")
    freezer.move_to(TODAY + timedelta(days=41))
    assert _asked(entry) == {}
    freezer.move_to(TODAY + timedelta(days=42))
    assert _asked(entry) == {"Aardbei": "growing"}
    for day in (datetime(2027, 12, 25, 12, tzinfo=UTC), datetime(2028, 2, 5, 12, tzinfo=UTC)):
        freezer.move_to(day)
        assert _asked(entry) == {}


async def test_later(hass: HomeAssistant, entry, freezer) -> None:
    """Later asks again after a week, also after a restart."""
    await _log(hass, "Radijs", "sow_outdoors", 9)
    await _answer(hass, "sprouted", "later", plant="Radijs")
    assert _asked(entry) == {}
    assert entry.runtime_data.garden.find("Radijs").log[-1]["action"] == "sow_outdoors"
    fresh = Garden(hass)
    await fresh.async_load()
    assert fresh.snoozed == entry.runtime_data.garden.snoozed != {}
    freezer.move_to(TODAY + timedelta(days=7))
    assert _asked(entry) == {"Radijs": "sprouted"}


# ---------- severe weather ----------


async def test_hail_and_storm(hass: HomeAssistant, entry, freezer) -> None:
    """A short hailstorm is remembered, asked about the next day, and damage is followed up."""
    await _log(hass, "Tomaat", "plant_out", 1)
    await _log(hass, "Sla", "sow_outdoors", 5)
    await _log(hass, "Paprika", "sow_indoors", 5)  # still on the windowsill
    await _weather(hass, "hail", wind_gust_speed=25, wind_speed_unit="m/s")
    await _weather(hass, "sunny")
    data = entry.runtime_data
    assert weather_question(data, DAY) is None  # look afterwards
    freezer.move_to(TODAY + timedelta(days=1))
    asked = checkups(data, DAY + timedelta(days=1), "nl")["weather"]
    assert asked["what"] == "15 mei: hagel, harde wind (90 km/u)"
    assert {plant["name"] for plant in asked["plants"]} == {"Tomaat", "Sla"}

    tomato = data.garden.find("Tomaat")
    photo = "media-source://media_source/local/moestuin/hagel.jpg"
    advice = await _answer(hass, "weather", "bad", damaged=[tomato.uid], until=asked["until"], photo=photo)
    assert advice.startswith("Na hagel:") and "Na storm:" in advice
    assert tomato.log[-1]["note"] == "Schade door het weer (15 mei: hagel, harde wind (90 km/u))"
    assert tomato.log[-1]["photo"] == photo
    assert not any(item["action"] == "checkup" for item in data.garden.find("Sla").log)
    assert weather_question(data, DAY + timedelta(days=1)) is None
    with pytest.raises(ServiceValidationError):
        await _answer(hass, "weather", "good")

    freezer.move_to(TODAY + timedelta(days=11))
    assert _asked(entry)["Tomaat"] == "settled"  # planted out just before
    await _answer(hass, "settled", "good", plant="Tomaat")


async def test_recovery(hass: HomeAssistant, entry, freezer) -> None:
    """Ten days after damage Harvestino asks whether the plant recovered."""
    await _log(hass, "Aardbei", "plant_out", 400)
    await _weather(hass, "hail")
    freezer.move_to(TODAY + timedelta(days=1))
    await _answer(hass, "weather", "bad", damaged=["Aardbei"])
    freezer.move_to(TODAY + timedelta(days=10))
    assert _asked(entry) == {}
    freezer.move_to(TODAY + timedelta(days=11))
    assert _asked(entry) == {"Aardbei": "recovered"}
    assert "Knip" in await _answer(hass, "recovered", "bad", plant="Aardbei")
    freezer.move_to(TODAY + timedelta(days=21))
    assert _asked(entry) == {"Aardbei": "recovered"}
    await _answer(hass, "recovered", "good", plant="Aardbei")
    assert _asked(entry) == {}


@pytest.mark.parametrize("forecast", [{"forecast": make_forecast([8] * 6, [15] * 6, [42, 0, 0, 0, 0, 0])}])
async def test_rain_counts_when_it_fell(hass: HomeAssistant, entry, freezer) -> None:
    """Rain in the forecast is not enough; and it does not reach the greenhouse."""
    events = entry.runtime_data.garden.weather_events
    await hass.services.async_call(DOMAIN, "save_bed", {"name": "Kas", "location": "greenhouse"}, blocking=True)
    await _log(hass, "Tomaat", "plant_out", 1, bed="Kas")
    assert events == []
    await _weather(hass, "pouring")
    assert entry.runtime_data.garden.weather_events == [{"date": "2027-05-15", "kind": "rain", "value": 42}]
    freezer.move_to(TODAY + timedelta(days=1))
    assert weather_question(entry.runtime_data, DAY + timedelta(days=1)) is None
    await _log(hass, "Sla", "sow_outdoors", 2)
    found = weather_question(entry.runtime_data, DAY + timedelta(days=1))
    assert [plant.name for plant in found["plants"]] == ["Sla"]


async def test_frost_only_for_tender_plants(hass: HomeAssistant, entry) -> None:
    """Night frost is asked about the same morning, for plants that cannot take it."""
    await _log(hass, "Tomaat", "plant_out", 1)
    await _log(hass, "Boerenkool", "plant_out", 1)
    await _weather(hass, "clear-night", temperature=30, temperature_unit="°F")
    found = weather_question(entry.runtime_data, DAY)
    assert [plant.name for plant in found["plants"]] == ["Tomaat"]
    assert found["events"][0]["value"] == -1.1


async def test_ordinary_weather_and_empty_garden(hass: HomeAssistant, entry, freezer) -> None:
    """A breeze is no storm, and without plants outside there is nothing to ask."""
    await _weather(hass, "rainy", wind_speed=40, wind_gust_speed=60, wind_speed_unit="km/h")
    assert entry.runtime_data.garden.weather_events == []
    await _weather(hass, "hail")
    freezer.move_to(TODAY + timedelta(days=1))
    assert weather_question(entry.runtime_data, DAY + timedelta(days=1)) is None


# ---------- messages ----------


@pytest.fixture
def buttons(hass: HomeAssistant, entry) -> list:
    """Send to the Home Assistant app, which knows buttons."""
    calls: list = []

    async def capture(call) -> None:
        calls.append(call.data)

    hass.services.async_register("notify", "mobile_app_phone", capture)
    hass.config_entries.async_update_entry(entry, options={CONF_NOTIFY_SERVICE: "notify.mobile_app_phone"})
    return calls


async def _morning(hass: HomeAssistant, freezer, day: date) -> None:
    moment = datetime(day.year, day.month, day.day, 8, tzinfo=dt_util.get_default_time_zone())
    freezer.move_to(moment)
    async_fire_time_changed(hass, moment)
    await hass.async_block_till_done(wait_background_tasks=True)


async def test_message_after_hail(hass: HomeAssistant, entry, buttons, freezer) -> None:
    """The morning after there is one message; a button in it answers the question."""
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await _log(hass, "Sla", "sow_outdoors", 3)
    await _weather(hass, "hail")
    await _weather(hass, "sunny")
    await _morning(hass, freezer, date(2027, 5, 16))
    assert [call["message"] for call in buttons] == [
        "Zwaar weer in je moestuin, 15 mei: hagel. Hoe staan je planten erbij? Kijk vooral bij: Sla."
    ]
    good, look = buttons[0]["data"]["actions"]
    assert look == {"action": "URI", "title": "Schade doorgeven", "uri": "/moestuin"}
    await _morning(hass, freezer, date(2027, 5, 17))
    assert len(buttons) == 1  # not every day again
    data = entry.runtime_data
    assert weather_question(data, date(2027, 5, 17))
    hass.bus.async_fire("mobile_app_notification_action", {"action": good["action"]})
    await hass.async_block_till_done()
    assert weather_question(data, date(2027, 5, 17)) is None


async def test_other_notifiers_get_no_buttons(hass: HomeAssistant, entry, notifications, freezer) -> None:
    """Notify actions that do not know buttons get only the text."""
    await _log(hass, "Sla", "sow_outdoors", 3)
    await _weather(hass, "hail")
    await _weather(hass, "sunny")
    await _morning(hass, freezer, date(2027, 5, 16))
    assert len(notifications) == 1 and "data" not in notifications[0].data


async def test_questions_in_the_weekend_overview(hass: HomeAssistant, entry, notifications, freezer) -> None:
    """On Saturday everything is in one message."""
    freezer.move_to(TODAY - timedelta(days=1))
    await _log(hass, "Sla", "sow_outdoors", 10)
    await _weather(hass, "hail")
    await _weather(hass, "sunny")
    await _morning(hass, freezer, DAY)
    assert len(notifications) == 1
    message = notifications[0].data["message"]
    assert "Zwaar weer in je moestuin, 14 mei: hagel." in message
    assert message.endswith("Hoe gaat het ermee? Al opgekomen: Sla?")


async def test_without_the_overview_or_the_questions(hass: HomeAssistant, entry) -> None:
    """The questions also come without the weekend overview, unless they are turned off."""
    await _log(hass, "Sla", "sow_outdoors", 11)
    hass.config_entries.async_update_entry(entry, options={CONF_NOTIFY_WEEKLY: False})
    assert "Hoe gaat het ermee? Al opgekomen: Sla?" in build_messages(entry.runtime_data, dt_util.now())
    hass.config_entries.async_update_entry(entry, options={CONF_NOTIFY_CHECKUPS: False})
    assert "opgekomen" not in " ".join(build_messages(entry.runtime_data, dt_util.now()))


async def test_heatwave_is_asked_about_once(hass: HomeAssistant, entry, notifications, freezer) -> None:
    """A week of great heat does not bring a message every day."""
    await _log(hass, "Sla", "sow_outdoors", 3)
    for day in range(1, 6):
        await _weather(hass, "sunny", temperature=36 + day / 10)
        await _morning(hass, freezer, DAY + timedelta(days=day))
    assert len([call for call in notifications if "grote hitte" in call.data["message"]]) == 1


async def test_websocket(hass: HomeAssistant, entry, hass_ws_client) -> None:
    """The dashboard gets the questions in its own language, with the last photo."""
    await _log(hass, "Sla", "sow_outdoors", 11)
    photo = "media-source://media_source/local/moestuin/sla.jpg"
    await _log(hass, "Sla", "photo", 2, photo=photo)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "moestuin/checkups", "language": "en"})
    result = (await client.receive_json())["result"]
    assert result["weather"] is None
    question = result["questions"][0]
    assert question["text"].endswith("is it coming up yet?")
    assert list(question["answers"]) == ["good", "partly", "bad"]
    assert question["last_photo"] == {"photo": photo, "date": "2027-05-13"}
