"""Tests for the temperature and rain of past years."""

from datetime import date, timedelta
import re

import pytest

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE

from custom_components.moestuin.const import CONF_LOCATION
from custom_components.moestuin.history import ARCHIVE_URL, FORECAST_URL, period, summarize

TODAY = date(2027, 5, 15)


def weather_of(day: date) -> tuple[float, float, float]:
    """One frost in spring (10 April) and one in autumn (20 October), and rain every fifth day."""
    frost = (day.month, day.day) in ((4, 10), (10, 20))
    return (15.0 + (day.year == 2027) * 2, -2.0 if frost else 5.0, 5.0 if day.day % 5 == 0 else 0.0)


def answer(first: date, last: date, unknown: int = 0) -> dict:
    """An Open-Meteo answer; the last days can still be unknown."""
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    rows = [weather_of(day) if (last - day).days >= unknown else (None, None, None) for day in days]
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
    """The archive misses the last two days; the forecast service has them."""
    aioclient_mock.get(re.compile(re.escape(ARCHIVE_URL)), json=answer(date(2017, 1, 1), date(2027, 5, 14), 2))
    aioclient_mock.get(re.compile(re.escape(FORECAST_URL)), json=answer(date(2027, 5, 1), TODAY))
    return aioclient_mock


def calls(mock) -> list:
    """The requests to Open-Meteo."""
    return [call for call in mock.mock_calls if "open-meteo" in str(call[1])]


async def ask(client) -> dict:
    """Ask for the history like the screen does."""
    await client.send_json_auto_id({"type": "moestuin/weather_history"})
    return await client.receive_json()


async def test_history(hass, entry, open_meteo, hass_ws_client, freezer) -> None:
    """The history is fetched when asked for, once a day, and only the last days again."""
    assert not calls(open_meteo)
    client = await hass_ws_client(hass)
    result = (await ask(client))["result"]
    assert (result["start"], result["end"]) == ("2017-01-01", "2027-05-14")
    assert len(result["high"]) == len(result["rain"]) == (date(2027, 5, 14) - date(2017, 1, 1)).days + 1
    assert None not in result["low"]
    assert result["place"]["latitude"] == 52.09
    assert result["stale"] is False
    assert len(calls(open_meteo)) == 2
    query = calls(open_meteo)[0][1].query
    assert (query["start_date"], query["end_date"]) == ("2017-01-01", "2027-05-14")

    await ask(client)
    assert len(calls(open_meteo)) == 2

    freezer.move_to("2027-05-16 12:00:00+00:00")
    await ask(client)
    assert calls(open_meteo)[2][1].query["start_date"] == "2027-04-30"


async def test_kept_on_disk(hass, entry, open_meteo, hass_ws_client) -> None:
    """After a restart nothing is fetched again, but another place starts afresh."""
    client = await hass_ws_client(hass)
    await ask(client)
    assert await hass.config_entries.async_reload(entry.entry_id)
    assert (await ask(client))["success"]
    assert len(calls(open_meteo)) == 2

    hass.config_entries.async_update_entry(entry, options={CONF_LATITUDE: 51.05, CONF_LONGITUDE: 3.7212})
    assert await hass.config_entries.async_reload(entry.entry_id)
    result = (await ask(client))["result"]
    assert (result["place"]["latitude"], result["place"]["longitude"]) == (51.05, 3.72)
    query = calls(open_meteo)[2][1].query
    assert (query["latitude"], query["longitude"], query["start_date"]) == ("51.05", "3.72", "2017-01-01")


async def test_service_down(hass, entry, aioclient_mock, hass_ws_client, freezer) -> None:
    """Without a connection there is an error, or the days that were fetched before."""
    aioclient_mock.get(re.compile("open-meteo"), status=500)
    client = await hass_ws_client(hass)
    assert (await ask(client))["success"] is False

    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile(re.escape(ARCHIVE_URL)), json=answer(date(2017, 1, 1), date(2027, 5, 14)))
    aioclient_mock.get(re.compile(re.escape(FORECAST_URL)), status=500)
    assert (await ask(client))["result"]["stale"] is False

    freezer.move_to("2027-05-17 12:00:00+00:00")
    aioclient_mock.clear_requests()
    aioclient_mock.get(re.compile("open-meteo"), status=500)
    result = (await ask(client))["result"]
    assert result["stale"] is True
    assert result["end"] == "2027-05-14"


def test_figures() -> None:
    """Months and years are compared with the same days in other years."""
    days = {}
    day = date(2017, 1, 1)
    while day < TODAY:
        days[day] = weather_of(day)
        day += timedelta(days=1)
    result = summarize(days, TODAY)
    this_year, last_year = result["years"][:2]
    assert [year["year"] for year in result["years"]] == list(range(2027, 2016, -1))
    assert len(this_year["months"]) == 5
    may = this_year["months"][-1]
    assert (may["end"], may["high"], may["rain"], may["dry_days"]) == ("2027-05-14", 17, 10, 12)
    assert may["normal"]["high"] == 15
    assert may["normal"]["rain"] == 10  # the first fourteen days of May, not the whole month
    assert may["normal"]["years"] == 10
    assert last_year["total"]["normal"]["years"] == 9
    assert (last_year["last_frost"], last_year["first_frost"]) == ("2026-04-10", "2026-10-20")
    assert last_year["usual_last_frost"] == "2026-04-10"
    # It can still freeze in May, so this year has no last frost yet.
    assert this_year["last_frost"] is None and this_year["usual_last_frost"] == "2027-04-10"
    assert result["recent"]["start"] == "2027-04-15"
    assert result["recent"]["normal"]["years"] == 10


def test_leap_day_and_new_year() -> None:
    """Periods with 29 February or New Year's Eve can be compared too."""
    days = {date(2020, 1, 1) + timedelta(days=n): (10.0, 2.0, 1.0) for n in range(365 * 7)}
    assert period(days, date(2024, 2, 1), date(2024, 2, 29), range(2020, 2027))["normal"]["years"] >= 5
    assert period(days, date(2025, 12, 20), date(2026, 1, 18), range(2020, 2027))["normal"]["years"] == 5
    assert period(days, date(2030, 1, 1), date(2030, 1, 31), range(2020, 2027)) is None


async def test_change_location(hass, entry) -> None:
    """The location can be changed in the settings, and the climate follows it."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    marker = next(key for key in result["data_schema"].schema if key == CONF_LOCATION)
    assert marker.default() == {CONF_LATITUDE: 52.09, CONF_LONGITUDE: 5.12}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"weather_entity": "weather.home", CONF_LOCATION: {CONF_LATITUDE: 41.9, CONF_LONGITUDE: 12.5}},
    )
    await hass.async_block_till_done()
    assert CONF_LOCATION not in entry.options
    assert entry.options[CONF_LATITUDE] == 41.9
    assert entry.runtime_data.history.latitude == 41.9
    assert entry.runtime_data.crops.zone in ("mild", "warm")
