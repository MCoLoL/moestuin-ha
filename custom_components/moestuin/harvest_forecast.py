"""When a plant can be harvested, from the warmth it has had and the warmth to come.

A plant grows with the warmth above a minimum: a warm spring brings the harvest forward, a cold
one puts it off. How much warmth a crop needs follows from its own "days to harvest": the warmth
of that many days in an average Dutch season, after its usual sowing or planting month. From the
day it was started we add up the real temperatures, then the forecast, and after that every past
year in turn. The spread between those years is the margin that is shown.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from functools import lru_cache, partial
from statistics import median
from typing import TYPE_CHECKING, Any, Final

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.util import dt as dt_util

from .const import (
    ACTION_HARVEST,
    ACTION_PLANT_OUT,
    ACTION_SOW_INDOORS,
    ACTION_SOW_OUTDOORS,
    ACTIONS,
    CONTINENTAL,
    DOMAIN,
    IN_GROUND_ACTIONS,
    LOG_SET_OUT,
    MILD,
    NORDIC,
    TURNED_AROUND,
)
from .locations import DAY_WARMTH_C, NIGHT_WARMTH_C

if TYPE_CHECKING:
    from .crops import CropDatabase
    from .data import MoestuinData
    from .garden import GardenPlant
    from .history import Day

# De Bilt, average highest and lowest temperature per month (KNMI, 1991-2020, rounded).
USUAL_HIGH: Final = (6.1, 7.0, 10.6, 14.9, 18.5, 21.2, 23.3, 22.9, 19.4, 14.7, 9.7, 6.7)
USUAL_LOW: Final = (0.8, 0.5, 2.2, 4.4, 8.1, 11.0, 13.1, 12.6, 10.0, 6.9, 3.6, 1.4)
# Real days are warmer or colder than the average; near the minimum that matters.
USUAL_SPREAD: Final = ((-5.0, -4.0), (0.0, 0.0), (5.0, 4.0))

MAX_WARMTH_C: Final = 30.0  # above this a plant does not grow faster
# Head start of a young plant when it goes into the garden, and how long raising it takes.
MAX_HEAD_START_DAYS: Final = 42
RAISING_DAYS: Final = (21, 70)
MAX_WAIT_DAYS: Final = 120  # a plant that is ready early stays inside at most this long

MAX_LATE_DAYS: Final = 45  # outside the planting months it is not worth planting out after this
MAX_AGE_DAYS: Final = 300  # older plants are perennials, or were never ticked off
MAX_DAYS: Final = 400
MIN_YEARS: Final = 3
# A plant is no clock: the warmth it needs differs by about this much.
NEED_MARGINS: Final = (0.93, 1.0, 1.07)
MAX_MARGIN_DAYS: Final = 60  # with more than this the last day says nothing
# Plants that take this much frost can go on growing after the winter.
HARDY_C: Final = -5
HARDY_HARD_WINTER_C: Final = -10
HARD_WINTERS: Final = (CONTINENTAL, NORDIC)
SOFT_WINTERS: Final = (MILD, *TURNED_AROUND)
LATE_SLACK_DAYS: Final = 15
LATE_NEXT_DAYS: Final = 90
# Further than this before or after the harvest months the calendar knows better.
OFF_CALENDAR_DAYS: Final = (45, 60)
MAX_GROWING_DAYS: Final = 240  # crops that take longer are biennials and perennials

# These wait for the length of the day, the cold of winter or being dug up, not for warmth.
NOT_BY_WARMTH: Final = frozenset(
    {"garlic", "elephant_garlic", "chicory", "jerusalem_artichoke", "oca", "ulluco", "mashua", "alfalfa"}
)


@dataclass(frozen=True, slots=True)
class HarvestForecast:
    """The expected first harvest of one plant."""

    earliest: date | None
    likely: date | None
    latest: date | None  # None: it can take until after the winter
    progress: int  # percentage of the warmth it needs
    too_late: bool = False  # not ripe before the season ends
    plant_out: date | None = None  # still inside: counted from planting out on this day

    def as_dict(self) -> dict[str, Any]:
        """Return the form for the dashboard."""
        return {
            **{
                key: value.isoformat() if (value := getattr(self, key)) else None
                for key in ("earliest", "likely", "latest", "plant_out")
            },
            "progress": self.progress,
            "too_late": self.too_late,
        }


# ---------- how much warmth a crop needs ----------


def base_temperature(min_temp_c: float) -> float:
    """Return the temperature above which a crop grows, from the cold it can take."""
    if min_temp_c >= 9:
        return 10.0  # tomato, beans, cucumber
    return 7.0 if min_temp_c >= 0 else 4.0


def warmth(high: float, low: float, base: float) -> float:
    """Return the growing warmth of one day (degree days)."""
    return (min(max(high, base), MAX_WARMTH_C) + min(max(low, base), MAX_WARMTH_C)) / 2 - base


@lru_cache(maxsize=8)
def _usual_year(base: float) -> tuple[float, ...]:
    """Return the usual warmth of every day of the year."""
    result = []
    for number in range(366):
        place = (number - 14.5) / 30.5  # the average of a month belongs to the middle of it
        month, part = int(place // 1), place % 1

        def at(values: tuple[float, ...], month: int = month, part: float = part) -> float:
            return values[month % 12] * (1 - part) + values[(month + 1) % 12] * part

        high, low = at(USUAL_HIGH), at(USUAL_LOW)
        result.append(sum(warmth(high + up, low + down, base) for up, down in USUAL_SPREAD) / len(USUAL_SPREAD))
    return tuple(result)


def raising_days(details: Mapping[str, Any]) -> int:
    """Return how long a young plant is usually raised before it is planted out."""
    sown = details[ACTION_SOW_INDOORS] or details[ACTION_SOW_OUTDOORS]
    if not sown or not details[ACTION_PLANT_OUT]:
        return 0
    days = (details[ACTION_PLANT_OUT][0] - sown[0]) % 12 * 30
    return min(max(days, RAISING_DAYS[0]), RAISING_DAYS[1])


def needed_warmth(details: Mapping[str, Any], planted: bool) -> float | None:
    """Return the warmth from sowing (or planting out) to the first harvest.

    The details must have the calendar for the Dutch climate.
    """
    if not (days := details.get("days_to_harvest")):
        return None
    if planted:
        days -= min(raising_days(details), MAX_HEAD_START_DAYS, days // 3)
    first, second = (ACTION_PLANT_OUT, ACTION_SOW_OUTDOORS) if planted else (ACTION_SOW_OUTDOORS, ACTION_PLANT_OUT)
    if not (months := details[first] or details[second]):
        return None
    usual = _usual_year(base_temperature(details["min_temp_c"]))
    month = months[(len(months) - 1) // 2]
    start = date(2001, month, 15)
    # Parsnips are ready in September but dug from October: the calendar goes first.
    if harvest := details[ACTION_HARVEST]:
        wait = 0
        while (start + timedelta(days=wait)).month not in harvest:
            wait += 1
        days = max(days, wait)
    offset = start.timetuple().tm_yday - 1
    if days > MAX_GROWING_DAYS:
        return None
    return sum(usual[(offset + n) % 365] for n in range(days))


def _reference(crops: CropDatabase, plant: GardenPlant) -> tuple[dict[str, Any], float] | None:
    """Return the Dutch calendar of a plant, and how slow its variety is compared with others."""
    if not plant.crop_id or (known := crops.lowland(plant.variety or plant.crop_id)) is None:
        return None
    crop, variety = known
    details = {
        **{action: list(crop.months(action)) for action in ACTIONS},
        "days_to_harvest": crop.days_to_harvest,
        "min_temp_c": crop.min_temp_c,
    }
    factor = 1.0
    if variety:
        details.update({key: value for key, value in variety.details.items() if key in ACTIONS or key == "min_temp_c"})
        # Seed packets count from planting, the list from sowing: only compare varieties with each other.
        if days := variety.details.get("days_to_harvest"):
            factor = days / median(
                other for v in crops.varieties_of(crop.id) if (other := v.details.get("days_to_harvest"))
            )
    return details, factor


# ---------- the forecast ----------


def _quantile(values: list[date], part: float) -> date:
    return sorted(values)[round((len(values) - 1) * part)]


def _same_day(day: date, year: int) -> date:
    try:
        return day.replace(year=year)
    except ValueError:  # 29 February
        return date(year, 2, 28)


class _Weather:
    """Temperatures of any day: measured, forecast, or as in one of the past years."""

    def __init__(self, days: Mapping[date, Day], coming: Mapping[date, tuple[float, float]], today: date) -> None:
        self._known: dict[date, tuple[float, float]] = {
            **{day: (values[0], values[1]) for day, values in days.items() if None not in values[:2]},  # type: ignore[misc]
        }
        self._past = dict(self._known)
        self._known.update({day: values for day, values in coming.items() if day >= today})
        self._today = today
        # A year counts when the days that are filled in from it are there.
        self.years = [
            year
            for year in range(min(days).year, today.year)
            if sum(date(year, 1, 1) <= day <= date(year, 12, 31) for day in self._past) >= 360
        ]

    def temperatures(self, day: date, year: int) -> tuple[float, float] | None:
        """Return the highest and lowest temperature; unknown days are taken from a past year."""
        if day in self._known:
            return self._known[day]
        for back in (0, 1):  # the last year has no next year yet
            if found := self._past.get(_same_day(day, year + day.year - self._today.year - back)):
                return found
        return None


def _days_until(needed: list[float], start: date, of_day: Callable[[date], float]) -> list[date | None]:
    """Return on which day each amount of warmth is reached; the amounts go up."""
    result: list[date | None] = []
    total = 0.0
    for number in range(MAX_DAYS):
        day = start + timedelta(days=number)
        total += of_day(day)
        while total >= needed[len(result)]:
            result.append(day)
            if len(result) == len(needed):
                return result
    return result + [None] * (len(needed) - len(result))


def _near_harvest(day: date, harvest: list[int], before: int, after: int) -> bool:
    """Return whether a harvest month is at most so many days before or after a day."""
    return any((day + timedelta(days=n)).month in harvest for n in (*range(-before, after, 5), after))


def _too_late(likely: date, start: date, harvest: list[int], zone: str) -> bool:
    """Return whether a plant that can't take the winter misses its harvest season."""
    if not harvest:
        return False
    passed = any((start + timedelta(days=n)).month in harvest for n in range(0, (likely - start).days, 7))
    if passed and zone not in SOFT_WINTERS and any(
        start < date(year, 1, 15) <= likely for year in range(start.year, likely.year + 1)
    ):
        return True
    return passed and not _near_harvest(likely, harvest, LATE_SLACK_DAYS, LATE_NEXT_DAYS)


def _start(plant: GardenPlant, today: date) -> tuple[date, str] | None:
    """Return when and how the plant started: in the ground, or else inside."""
    for actions in (IN_GROUND_ACTIONS, [ACTION_SOW_INDOORS]):
        started = [(date.fromisoformat(item["date"]), item["action"]) for item in plant.log if item["action"] in actions]
        if started:
            first = min(started)
            return first if 0 <= (today - first[0]).days <= MAX_AGE_DAYS else None
    return None


def _planting_day(sown: date, raising: int, months: list[int], today: date) -> date | None:
    """Return when a plant that is still inside will probably go out, or nothing when that time is long gone."""
    ready = sown + timedelta(days=raising)
    day = max(today, ready)
    # A little late is still this season; do not wait for next year.
    for number in range(MAX_WAIT_DAYS):
        if (later := day + timedelta(days=number)).month in months:
            return later
    return day if (day - ready).days <= MAX_LATE_DAYS else None


def forecast_plant(
    crops: CropDatabase, plant: GardenPlant, location: str, weather: _Weather, today: date
) -> HarvestForecast | None:
    """Return the expected harvest of one plant, or nothing when warmth does not tell."""
    if plant.harvested or plant.kind == "green_manure" or plant.crop_id in NOT_BY_WARMTH:
        return None
    if any(item["action"] == ACTION_HARVEST for item in plant.log):
        return None  # the first harvest is in
    if len(weather.years) < MIN_YEARS or not (started := _start(plant, today)):
        return None
    if not (reference := _reference(crops, plant)):
        return None
    details, factor = reference
    start, action = started
    months = plant.months(location)
    plant_out = None
    if action == ACTION_SOW_INDOORS:
        if not details[ACTION_PLANT_OUT]:
            return None  # sprouts
        plant_out = _planting_day(start, raising_days(details), months[ACTION_PLANT_OUT], today)
        if plant_out is None:
            return None
        start = plant_out
    # A date without more is noted as planted out, also for carrots.
    planted = action in (ACTION_SOW_INDOORS, LOG_SET_OUT) or (
        action == ACTION_PLANT_OUT and bool(details[ACTION_PLANT_OUT])
    )
    if (needed := needed_warmth(details, planted)) is None:
        return None
    needed *= factor
    base = base_temperature(details["min_temp_c"])
    more_day, more_night = DAY_WARMTH_C.get(location, 0.0), NIGHT_WARMTH_C.get(location, 0.0)

    def of_day(year: int, day: date) -> float:
        found = weather.temperatures(day, year)
        return warmth(found[0] + more_day, found[1] + more_night, base) if found else 0.0

    amounts = [needed * margin for margin in NEED_MARGINS]
    found = [day for year in weather.years for day in _days_until(amounts, start, partial(of_day, year))]
    last = weather.years[-1]
    so_far = sum(of_day(last, start + timedelta(days=n)) for n in range((today - start).days))
    progress = min(100, round(so_far / needed * 100))
    ripe = [day for day in found if day]
    tender = details["min_temp_c"] > (HARDY_HARD_WINTER_C if crops.zone in HARD_WINTERS else HARDY_C)
    if len(ripe) * 2 <= len(found):
        # Most years are not warm enough at all.
        return HarvestForecast(None, None, None, progress, True, plant_out) if tender else None
    ripe += [date.max] * (len(found) - len(ripe))
    likely = _quantile(ripe, 0.5)
    if tender and _too_late(likely, start, months[ACTION_HARVEST], crops.zone):
        return HarvestForecast(None, None, None, progress, True, plant_out)
    # Perennials and winter crops sown in autumn wait for their own season, whatever the warmth.
    if (harvest := months[ACTION_HARVEST]) and not _near_harvest(likely, harvest, *OFF_CALENDAR_DAYS):
        return None
    earliest, latest = _quantile(ripe, 0.1), _quantile(ripe, 0.9)
    # In a cold autumn growth stops: then it is after the winter, or never.
    if (latest - earliest).days > MAX_MARGIN_DAYS or (tender and _too_late(latest, start, months[ACTION_HARVEST], crops.zone)):
        latest = None
    return HarvestForecast(earliest, likely, latest, progress, False, plant_out)


class HarvestForecasts:
    """The forecasts for the garden, kept until the day, the garden or the weather changes."""

    def __init__(self) -> None:
        """Start without forecasts."""
        self._found: dict[str, HarvestForecast] = {}
        self._key: tuple[Any, ...] | None = None

    def get(self, uid: str, today: date) -> HarvestForecast | None:
        """Return the forecast of a plant as it was last worked out, if that was today."""
        return self._found.get(uid) if self._key and self._key[0] == today else None

    async def async_update(self, hass: HomeAssistant, data: MoestuinData, fetch: bool = False) -> dict[str, HarvestForecast]:
        """Work out the forecasts.

        Without `fetch`, past weather is only used when it was fetched before. Raises
        HomeAssistantError when there is none and it can't be fetched.
        """
        today = dt_util.now().date()
        plants = [(plant, data.garden.location_of(plant)) for plant in data.garden.growing if _start(plant, today)]
        days = await data.history.async_days(fetch) if plants else {}
        if not days:
            self._found, self._key = {}, None
            return {}
        coming = {
            day.day: (day.high, day.low)
            for day in (data.weather.data.days if data.weather.data else [])
            if day.high is not None and day.low is not None
        }
        key = (
            today,
            max(days),
            tuple(coming.items()),
            tuple((p.uid, p.crop_id, p.variety, place, str(p.log)) for p, place in plants),
        )
        if key != self._key:
            self._found = await hass.async_add_executor_job(_forecast_all, data.crops, plants, days, coming, today)
            self._key = key
        return self._found


def _forecast_all(
    crops: CropDatabase,
    plants: list[tuple[GardenPlant, str]],
    days: dict[date, Day],
    coming: dict[date, tuple[float, float]],
    today: date,
) -> dict[str, HarvestForecast]:
    weather = _Weather(days, coming, today)
    return {
        plant.uid: found
        for plant, location in plants
        if (found := forecast_plant(crops, plant, location, weather, today))
    }


# ---------- websocket ----------


@callback
def async_register_harvest_forecast(hass: HomeAssistant) -> None:
    """Register the websocket command."""
    websocket_api.async_register_command(hass, ws_harvest_forecast)


@websocket_api.websocket_command({vol.Required("type"): "moestuin/harvest_forecast"})
@websocket_api.async_response
async def ws_harvest_forecast(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send the expected harvest per plant."""
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is ConfigEntryState.LOADED:
            break
    else:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Moestuin is not loaded")
        return
    data: MoestuinData = entry.runtime_data
    try:
        found = await data.forecasts.async_update(hass, data, fetch=True)
    except HomeAssistantError as err:
        connection.send_error(msg["id"], websocket_api.ERR_HOME_ASSISTANT_ERROR, str(err))
        return
    connection.send_result(msg["id"], {"plants": {uid: item.as_dict() for uid, item in found.items()}})
