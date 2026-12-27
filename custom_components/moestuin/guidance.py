"""Step by step: what to do with a plant, from seed to harvest, for people who never did this.

Works out for every plant in the garden which steps it goes through, which one it is at and
how to do it. The texts and the sowing data are in data/steps.json; the extra jobs of a crop
(earthing up, tying in) come from data/activities.json.

A step is ticked off in the planting diary, so everything else in the app knows about it too.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .climate import frost_season, water_season
from .const import (
    ACTION_HARVEST,
    ACTION_PLANT_OUT,
    ACTION_SOW_INDOORS,
    ACTION_SOW_OUTDOORS,
    ACTIONS,
    DEFAULT_LANGUAGE,
    DOMAIN,
    IN_GROUND_ACTIONS,
    LANGUAGES,
    LOG_CARE,
    LOG_FERTILIZE,
    LOG_PRICK_OUT,
    LOG_SET_OUT,
    LOG_THIN,
    LOG_WATER,
)
from .data import MoestuinData
from .garden import STARTS, Bed, GardenPlant
from .i18n import pick
from .jobs import Jobs
from .locations import COVERED, GREENHOUSE, POT
from .water import bed_water_status

# Steps that have no action of their own in the diary: "care", with the step as the job.
STEP_PREPARE = "prepare"
STEP_CHIT = "chit"
STEP_EMERGED = "emerged"
STEP_HARDEN = "harden"
STEP_DIG_IN = "dig_in"
STEP_FINISH = "finish"

# The ways to start a crop.
INDOORS = "indoors"
OUTDOORS = "outdoors"
YOUNG_PLANT = "young_plant"
SET_OUT = "set_out"
TRAY = "tray"  # sprouts: sown and eaten indoors


PREPARE_DAYS = 21  # before something goes in the ground
CHIT_DAYS = (42, 14)  # before planting potatoes
HARDEN_DAYS = 10
RAISING_DAYS = (28, 150)  # between sowing indoors and planting out: the least, and when it was given up
TRAY_DAYS = 14  # sprouts are eaten within this time
INDOOR_START_DAYS = 42  # head start of a plant that was raised indoors
UNKNOWN_GERMINATION = (7, 21)
NO_SHOW_DAYS = 14  # after the slowest seed should be up
QUICK_HARVEST_DAYS = 60  # a crop that is picked all at once
PERENNIAL_REST_DAYS = 60  # before the first harvest of a young perennial
MONTH_DAYS = 30


@dataclass(slots=True)
class Step:
    """One step of one plant."""

    id: str
    start: date
    end: date | None = None  # after this it no longer makes sense
    rank: int = 0  # doing a step with a higher rank means that this one is behind you
    action: str = LOG_CARE
    job: str | None = None
    done: dict[str, Any] | None = None  # the entry in the diary
    state: str = "later"  # done, passed, now or later


@dataclass(slots=True)
class _Life:
    """What the diary says about a plant."""

    entries: dict[str, dict[str, Any]] = field(default_factory=dict)  # first one per action or job
    last: dict[str, dict[str, Any]] = field(default_factory=dict)
    planned: dict[str, date] = field(default_factory=dict)  # dates in the future


def _read_log(plant: GardenPlant, today: date) -> _Life:
    life = _Life()
    for item in plant.log:
        key = item.get("job") or item["action"]
        # The questions about growth record "is it coming up?" as an answer.
        if item["action"] == "checkup":
            if item.get("question") != "sprouted" or item.get("answer") != "good":
                continue
            key = STEP_EMERGED
        day = date.fromisoformat(item["date"])
        if day > today:
            life.planned.setdefault(key, day)
            continue
        life.entries.setdefault(key, item)
        life.last[key] = item
    return life


def next_start(months: Collection[int], day: date) -> date:
    """Return the first day from this one on that falls in one of the months."""
    while day.month not in months:
        day = date(day.year + day.month // 12, day.month % 12 + 1, 1)
    return day


def period_end(months: Collection[int], day: date) -> date:
    """Return the last day of the period that this day is in."""
    for _ in range(12):
        day = date(day.year + day.month // 12, day.month % 12 + 1, 1)
        if day.month not in months:
            break
    return day - timedelta(days=1)


def first_harvest(plant: GardenPlant, months: Collection[int], ground: date, sown: bool, after: int = 0) -> date:
    """Return when the first harvest can be expected.

    after is the number of years a perennial needs before it can be harvested.
    """
    if after:
        return next_start(months, date(ground.year + after, 1, 1))
    days = plant.details.get("days_to_harvest")
    if days is None:
        days = PERENNIAL_REST_DAYS
    elif not sown:
        days = max(days - INDOOR_START_DAYS, 14)
    return next_start(months, ground + timedelta(days=days))


class Guide:
    """Works out the steps of one plant on one day."""

    def __init__(self, data: MoestuinData, plant: GardenPlant, today: date) -> None:
        """Initialize."""
        self._steps = data.steps
        self._jobs: Jobs = data.jobs
        self.plant = plant
        self._today = today
        self.zone = data.crops.zone
        self.location = data.garden.location_of(plant)
        self.bed: Bed | None = data.garden.find_bed(plant.bed_id)
        self.months = plant.months(self.location)
        self._crop = data.crops.get(plant.crop_id) if plant.crop_id else None
        info = data.year_plans.yields.get(self._crop)
        self.perennial = bool(info and info.perennial)
        self._harvest_after = info.harvest_after if info else 0
        self._groups = self._crop.groups if self._crop else ()
        if self.perennial and "fruit" in self._groups and "vegetable" not in self._groups:
            self._harvest_after = max(self._harvest_after, 1)  # not in the year it is planted
        self._grown_inside = not self.months[ACTION_PLANT_OUT] and not self.months[ACTION_SOW_OUTDOORS]
        self.life = _read_log(plant, today)
        self._forget_given_up()
        depth, *days = self._steps.seed.get(plant.crop_id or "", [None, *UNKNOWN_GERMINATION])
        self._depth: float | None = depth
        self._germination = (int(days[0]), int(days[1]))
        self.started = any(action in self.life.entries for action in STARTS)

    def _forget_given_up(self) -> None:
        """Begin again when seedlings were never planted out."""
        entries = self.life.entries
        if self._grown_inside or (sown := entries.get(ACTION_SOW_INDOORS)) is None:
            return
        old = (self._today - date.fromisoformat(sown["date"])).days > RAISING_DAYS[1]
        if old and not any(action in entries for action in IN_GROUND_ACTIONS):
            self.life = _Life(planned=self.life.planned)

    # ---------- how to begin ----------

    def routes(self) -> list[str]:
        """Return the ways this plant can be grown, the best one for today first."""
        entries = self.life.entries
        known = entries if self.started else self.life.planned
        if ACTION_SOW_INDOORS in known:
            return [TRAY if self._grown_inside else INDOORS]
        if ACTION_SOW_OUTDOORS in known:
            return [OUTDOORS]
        if LOG_SET_OUT in known:
            return [SET_OUT]
        if ACTION_PLANT_OUT in known:
            return [YOUNG_PLANT]

        starts: dict[str, date] = {}
        if months := self.months[ACTION_SOW_OUTDOORS]:
            starts[OUTDOORS] = next_start(months, self._today)
        if months := self.months[ACTION_SOW_INDOORS]:
            starts[TRAY if self._grown_inside else INDOORS] = next_start(months, self._today)
        if months := self.months[ACTION_PLANT_OUT]:
            starts[SET_OUT if self.plant.kind in ("bulb", "tuber") else YOUNG_PLANT] = next_start(months, self._today)
        # Bulbs, tubers and herbs that are usually bought: sowing them is for later.
        usual = SET_OUT if self.plant.kind in ("bulb", "tuber") else YOUNG_PLANT if self.plant.kind == "plant" else None
        # The one that can begin first. Of two that can begin now, the one with the least work.
        return sorted(starts, key=lambda route: (route != usual, starts[route]))

    # ---------- the steps in time ----------

    def steps(self, route: str) -> list[Step]:
        """Return the steps of one way to grow this plant, with where it is now."""
        steps = self._tray() if route == TRAY else self._grown(route)
        self._set_states(steps)
        return steps

    def _date(self, key: str) -> date | None:
        """Return when something was done, or is planned to be done."""
        if entry := self.life.entries.get(key):
            return date.fromisoformat(entry["date"])
        return self.life.planned.get(key)

    def _step(self, step_id: str, start: date, end: date | None, rank: int, action: str = LOG_CARE) -> Step:
        job = step_id if action == LOG_CARE else None
        return Step(step_id, start, end, rank, action, job, self.life.entries.get(step_id))

    def _tray(self) -> list[Step]:
        months = self.months[ACTION_SOW_INDOORS]
        sown = self._date(ACTION_SOW_INDOORS) or next_start(months, self._today)
        ripe = sown + timedelta(days=self.plant.details.get("days_to_harvest") or self._germination[1])
        return [
            self._step(ACTION_SOW_INDOORS, sown, None, 1, ACTION_SOW_INDOORS),
            self._step(ACTION_HARVEST, ripe, ripe + timedelta(days=TRAY_DAYS), 5, ACTION_HARVEST),
            self._step(STEP_FINISH, ripe + timedelta(days=TRAY_DAYS + 1), None, 6),
        ]

    def _grown(self, route: str) -> list[Step]:
        steps: list[Step] = []
        raised = route == INDOORS
        if raised:
            sown = self._date(ACTION_SOW_INDOORS) or next_start(self.months[ACTION_SOW_INDOORS], self._today)
            steps.append(self._step(ACTION_SOW_INDOORS, sown, None, 1, ACTION_SOW_INDOORS))
            up = self._add_emerged(steps, sown, rank=2)
            if self._pricks_out():
                steps.append(
                    self._step(LOG_PRICK_OUT, up + timedelta(days=7), up + timedelta(days=35), 3, LOG_PRICK_OUT)
                )
            action, months = ACTION_PLANT_OUT, self.months[ACTION_PLANT_OUT]
            earliest = sown + timedelta(days=RAISING_DAYS[0])
        else:
            action = {OUTDOORS: ACTION_SOW_OUTDOORS, SET_OUT: LOG_SET_OUT}.get(route, ACTION_PLANT_OUT)
            months = self.months[ACTION_SOW_OUTDOORS if route == OUTDOORS else ACTION_PLANT_OUT]
            earliest = self._today

        ground = self._date(action)
        if ground is None:
            ground = next_start(months, earliest) if months else earliest
            if months and period_end(months, ground) < self._today:
                ground = next_start(months, self._today)  # too late for this year
        steps.append(self._step(STEP_PREPARE, ground - timedelta(days=PREPARE_DAYS), None, 4))
        rank = 6
        if raised and self.location != GREENHOUSE:
            steps.append(self._step(STEP_HARDEN, ground - timedelta(days=HARDEN_DAYS), None, 5))
        if route == SET_OUT and any(job == STEP_CHIT for job, _ in self._jobs.rules_for(self.plant.crop_id)):
            first, last = CHIT_DAYS
            end = max(ground - timedelta(days=1), ground - timedelta(days=last))
            steps.append(self._step(STEP_CHIT, ground - timedelta(days=first), end, 4))
        steps.append(self._step(action, ground, None, rank, action))
        steps.extend(self._after_planting(ground, action))
        return sorted(steps, key=lambda step: (step.rank, step.start))

    def _add_emerged(self, steps: list[Step], sown: date, rank: int) -> date:
        """Add the wait for the seedlings, and return when they are up."""
        first, last = self._germination
        end = sown + timedelta(days=last + NO_SHOW_DAYS)
        steps.append(self._step(STEP_EMERGED, sown + timedelta(days=1), end, rank))
        return self._date(STEP_EMERGED) or sown + timedelta(days=(first + last) // 2)

    def _after_planting(self, ground: date, action: str) -> list[Step]:
        """Return the steps of a plant that is in the ground."""
        steps: list[Step] = []
        sown = action == ACTION_SOW_OUTDOORS
        if sown:
            up = self._add_emerged(steps, ground, rank=7)
            if self._thins() and not self._date(ACTION_PLANT_OUT):
                steps.append(self._step(LOG_THIN, up + timedelta(days=14), up + timedelta(days=42), 8, LOG_THIN))
        for job_id, rule in self._jobs.rules_for(self.plant.crop_id):
            job = self._jobs.jobs[job_id]
            if "after" not in rule or job.get("repeat") or job["category"] == "cuttings":
                continue
            low, high = rule["after"]
            start = ground + timedelta(days=low * MONTH_DAYS)
            steps.append(self._step(job_id, start, start + timedelta(days=max(high - low, 1) * MONTH_DAYS), 8))

        months = self.months[ACTION_HARVEST]
        if not months:
            return steps
        ripe = first_harvest(self.plant, months, ground, sown, self._harvest_after)
        if self.perennial and period_end(months, ripe) < self._today:
            ripe = next_start(months, self._today)  # it comes back every year
        end = period_end(months, ripe)
        if self.plant.crop_id in self._jobs.quick:
            end = min(end, ripe + timedelta(days=QUICK_HARVEST_DAYS))
        if self.plant.kind == "green_manure":
            steps.append(self._step(STEP_DIG_IN, ripe, None, 9))
            steps.append(self._step(STEP_FINISH, ripe + timedelta(days=21), None, 10))
            return steps
        steps.append(self._step(ACTION_HARVEST, ripe, end, 9, ACTION_HARVEST))
        if not self.perennial:
            steps.append(self._step(STEP_FINISH, end + timedelta(days=1), None, 10))
        return steps

    def _pricks_out(self) -> bool:
        return self.plant.crop_id not in self._jobs.no_pricking_out and self.plant.kind != "tuber"

    def _thins(self) -> bool:
        return self.plant.crop_id not in self._jobs.no_thinning and self.plant.kind in ("seed", "plant", None)

    def _set_states(self, steps: list[Step]) -> None:
        reached = max((step.rank for step in steps if step.done), default=-1)
        for step in steps:
            if step.id == ACTION_HARVEST and step.end and step.start <= self._today <= step.end:
                step.state = "now"  # one basket is not the whole harvest
            elif step.id == ACTION_HARVEST and self.perennial:
                step.state = "later"
            elif step.done:
                step.state = "done"
            elif step.rank < reached or (step.end and step.end < self._today):
                step.state = "passed"
            elif step.start <= self._today and self._comes_next(step, steps):
                step.state = "now"

    def _comes_next(self, step: Step, steps: list[Step]) -> bool:
        """Return whether nothing has to happen first: you can't harvest what was never sown."""
        return not any(
            other.rank < step.rank and other.id in STARTS and not other.done for other in steps if other is not step
        )

    # ---------- every week ----------

    def weekly(self, dry_beds: Collection[str]) -> list[dict[str, Any]]:
        """Return what comes back all the time in this part of the year."""
        entries, month, plant = self.life.entries, self._today.month, self.plant
        if not self.started:
            return []
        ground = next((self._date(action) for action in IN_GROUND_ACTIONS if action in entries), None)
        if ground is None:
            return [{"id": "sprouts" if self._grown_inside else "seedlings"}]
        items: list[dict[str, Any]] = []
        season = set(water_season(self.zone))
        if self.location in COVERED:  # no rain gets in, and spring starts earlier
            season |= {(number - 2) % 12 + 1 for number in season}
        dry = plant.bed_id in dry_beds
        if dry or month in season:
            items.append({"id": LOG_WATER, "due": dry, "action": LOG_WATER if dry else None})
        feed = plant.next_fertilize(self._today)
        if feed and month in plant.feed_months:
            due = feed <= self._today
            items.append(
                {"id": LOG_FERTILIZE, "due": due, "action": LOG_FERTILIZE if due else None, "date": feed.isoformat()}
            )
        for job_id, rule in self._jobs.rules_for(plant.crop_id):
            job = self._jobs.jobs[job_id]
            age = (self._today - ground).days
            if "season" in rule:
                wanted = month in self._jobs.season(rule["season"], self.zone) and age >= rule["min_age"] * MONTH_DAYS
            else:
                wanted = (
                    bool(job.get("repeat"))
                    and "after" in rule
                    and rule["after"][0] * MONTH_DAYS <= age <= (rule["after"][1] + 1) * MONTH_DAYS
                )
            if wanted and job["category"] != "cuttings" and not self._recently(job_id, job):
                items.append({"id": job_id, "job": job_id, "action": LOG_CARE})
        if self.location != POT and month in self._jobs.season("weeding", self.zone):
            items.append({"id": "weed"})
        return items

    def _recently(self, job_id: str, job: dict[str, Any]) -> bool:
        if (entry := self.life.last.get(job_id)) is None:
            return False
        days = (self._today - date.fromisoformat(entry["date"])).days
        return days < (7 if job.get("repeat") else 150)

    # ---------- texts ----------

    def _facts(self, route: str) -> tuple[set[str], dict[str, Any]]:
        """Return what is true for this plant, and the numbers to fill in."""
        details, crop_id = self.plant.details, self.plant.crop_id
        low = self.plant.min_temp_c
        values: dict[str, Any] = {
            "spacing": details.get("spacing_cm"),
            "rows": details.get("row_spacing_cm"),
            "temp": details.get("germination_min_c"),
            "depth": self._depth or None,
            "plant_depth": self._steps.plant_depth.get(crop_id or ""),
            "litres": details.get("water_l_m2_week"),
        }
        facts = {name for name, value in values.items() if value is not None}
        if crop_id in self._steps.seed:
            first, last = self._germination
            values |= {"gmin": first, "gmax": last, "late": last + NO_SHOW_DAYS}
            facts.add("germination")
        broadcast = self.plant.kind == "green_manure" or crop_id == "cress"
        big = crop_id in self._steps.big_seed
        tests = {
            "surface": self._depth == 0,
            "no_depth": self._depth is None,
            "broadcast": broadcast,
            "row_crop": not broadcast,
            "big_seed": big,
            "small_seed": not big,
            "indoors": route in (INDOORS, TRAY),
            "outdoors": route == OUTDOORS,
            "pot": self.location == POT,
            "bed": self.location != POT and route != TRAY,
            "garden": route != TRAY,
            "tender": low is None or low > 0,
            "hardy": low is not None and low <= 0,
            "frost_open": self.location not in COVERED and bool(frost_season(self.zone)),
            "same_depth": crop_id not in self._steps.own_depth,
            "legume": self.plant.family == "fabaceae",
            str(details.get("sun")): True,
            str(details.get("feeding")): True,
        }
        return facts | {name for name, true in tests.items() if true}, values

    def describe(self, step: Step, route: str, language: str) -> dict[str, Any]:
        """Return how to do a step."""
        facts, values = self._facts(route)
        values = {key: _number(value, language) for key, value in values.items()}
        known = self._steps.steps.get(step.id)
        if known is None:  # an extra job of this crop
            job = self._jobs.jobs[step.id]
            return {"title": pick(job["title"], language), "icon": "mdi:tools", "how": [pick(job["tip"], language)]}
        result: dict[str, Any] = {"title": pick(known["title"], language), "icon": known["icon"]}
        how: list[str] = []
        crop_id = self.plant.crop_id
        if step.id == ACTION_HARVEST:
            how.append(pick(self._steps.ripe(crop_id, self._groups, self.plant.kind), language))
        if crop_id in self._steps.only_special.get(step.id, ()):
            known = {}
        for line in known.get("how", ()):
            if facts.issuperset(line.get("when", ())):
                how.append(pick(line["text"], language).format(**values))
        if special := self._steps.special.get(step.id, {}).get(crop_id or ""):
            how.append(pick(special, language))
        result["how"] = how
        for key in ("need", "ready"):
            if text := known.get(key):
                text = pick(text, language)
                if "{spacing}" not in text or values["spacing"]:
                    result[key] = text.format(**values)
        return result

    def describe_weekly(self, item: dict[str, Any], language: str) -> dict[str, Any]:
        """Return the text of something that comes back every week."""
        item = {"due": False, "action": None, "job": None, "date": None, **item}
        if (known := self._steps.weekly.get(item["id"])) is None:
            job = self._jobs.jobs[item["id"]]
            return {**item, "icon": "mdi:tools", "title": pick(job["title"], language), "text": pick(job["tip"], language)}
        texts = [pick(known["text"], language)]
        if item["id"] == LOG_WATER:
            if self.location == POT:
                texts.append(pick(known["pot"], language))
            elif litres := self.plant.details.get("water_l_m2_week"):
                key = "covered" if self.location in COVERED else "amount"
                texts.append(pick(known[key], language).format(litres=_number(litres, language)))
        return {**item, "icon": known["icon"], "title": pick(known["title"], language), "text": " ".join(texts)}


def _number(value: Any, language: str) -> Any:
    if isinstance(value, float):
        text = f"{value:g}"
        return text if language == "en" else text.replace(".", ",")
    return value


def _pick_current(steps: Iterable[Step]) -> Step | None:
    """Return the step to look at: the first one to do now, or else the next one."""
    steps = list(steps)
    return next((step for step in steps if step.state == "now"), None) or min(
        (step for step in steps if step.state == "later"), key=lambda step: step.start, default=None
    )


def _as_dict(guide: Guide, step: Step, route: str, language: str) -> dict[str, Any]:
    return {
        "id": step.id,
        "state": step.state,
        "action": None if step.id == STEP_FINISH else step.action,
        "job": step.job if step.id != STEP_FINISH else None,
        "from": step.start.isoformat(),
        "until": step.end.isoformat() if step.end else None,
        # Before the plant is sown or planted, everything after that is a guess.
        "about": not guide.started and step.id not in STARTS,
        "done_on": step.done["date"] if step.done else None,
        "entry_id": step.done["id"] if step.done else None,
        **guide.describe(step, route, language),
    }


def summary(guide: Guide, language: str) -> dict[str, Any]:
    """Return where a plant is, in one line."""
    plant = guide.plant
    result: dict[str, Any] = {
        "uid": plant.uid,
        "name": plant.name,
        "crop_id": plant.crop_id,
        "icon": plant.details.get("icon"),
        "bed": guide.bed.name if guide.bed else None,
        "location": guide.location,
        "started": guide.started,
        "step": None,
        "steps": 0,
    }
    # Plants without a calendar were typed in by hand: there is nothing to go by.
    if not any(guide.months[action] for action in ACTIONS) or not (routes := guide.routes()):
        return result
    steps = guide.steps(routes[0])
    result["steps"] = len(steps)
    if step := _pick_current(steps):
        result["step"] = {
            "number": steps.index(step) + 1,
            "id": step.id,
            "state": step.state,
            "from": step.start.isoformat(),
            "about": not guide.started and step.id not in STARTS,
            "title": guide.describe(step, routes[0], language)["title"],
        }
    return result


def guidance(data: MoestuinData, today: date, language: str) -> list[dict[str, Any]]:
    """Return where every plant in the garden is."""
    return [summary(Guide(data, plant, today), language) for plant in data.garden.growing]


def plant_guidance(
    data: MoestuinData, plant: GardenPlant, today: date, language: str, dry_beds: Collection[str] = ()
) -> dict[str, Any]:
    """Return all steps of one plant, for every way to grow it."""
    guide = Guide(data, plant, today)
    result = summary(guide, language)
    routes = guide.routes() if result["steps"] else []
    result["routes"] = []
    for route in routes:
        steps = guide.steps(route)
        current = _pick_current(steps)
        result["routes"].append(
            {
                "id": route,
                "current": current.id if current else None,
                "steps": [_as_dict(guide, step, route, language) for step in steps],
            }
        )
    result["weekly"] = [guide.describe_weekly(item, language) for item in guide.weekly(dry_beds)] if routes else []
    return result


# ---------- for the screens ----------


@callback
def async_register_guidance(hass: HomeAssistant) -> None:
    """Register the websocket commands."""
    websocket_api.async_register_command(hass, ws_guidance)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "moestuin/guidance",
        vol.Optional("plant"): str,
        vol.Optional("language", default=DEFAULT_LANGUAGE): vol.In(LANGUAGES),
    }
)
@callback
def ws_guidance(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Send where all plants are, or all steps of one plant."""
    today = dt_util.now().date()
    for entry in hass.config_entries.async_entries(DOMAIN):
        if entry.state is not ConfigEntryState.LOADED:
            continue
        data: MoestuinData = entry.runtime_data
        if (uid := msg.get("plant")) is None:
            connection.send_result(msg["id"], {"plants": guidance(data, today, msg["language"])})
            return
        plant = data.garden.get(uid)
        if plant is None or plant.harvested:
            break
        dry = [
            bed.id
            for bed in data.garden.beds
            if bed.id == plant.bed_id and bed_water_status(hass, data.garden, bed, data.weather.data, today)["needs"]
        ]
        connection.send_result(msg["id"], plant_guidance(data, plant, today, msg["language"], dry))
        return
    connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Moestuin or this plant is not there")
