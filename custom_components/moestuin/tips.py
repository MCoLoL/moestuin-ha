"""Garden tips per month."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from .const import SUBTROPICAL, TEMPERATE, WARM, ZONES
from .i18n import Translations, load_data, pick
from .south import base_zone, is_southern, turn_month, turn_text

TIPS_FILE = Path(__file__).parent / "data" / "tips.json"


class Tips:
    """Monthly and general tips, in Dutch, English and the language of the user."""

    def __init__(self, monthly: dict[int, list[dict[str, str]]], general: list[dict[str, str]]) -> None:
        """Initialize the tips."""
        self._monthly = monthly
        self._general = general

    @classmethod
    def load(cls, path: Path = TIPS_FILE, language: str | None = None) -> Tips:
        """Load the tips from disk. Blocking: run it in the executor."""
        raw = load_data(path, Translations.load(language) if language else None)
        return cls({int(m): tips for m, tips in raw["monthly"].items()}, raw["general"])

    def for_month(self, month: int, language: str, zone: str = TEMPERATE) -> list[str]:
        """Return this month's tips for a climate zone, followed by the general tips."""
        tips = self._monthly.get(turn_month(month, zone), []) + self._general
        base = base_zone(zone)
        # The tips for warm climates also fit where summer is humid.
        base = WARM if base == SUBTROPICAL else base
        texts = [pick(tip, language) for tip in tips if base in tip.get("zones", ZONES)]
        return [turn_text(text, language) for text in texts] if is_southern(zone) else texts

    def of_the_day(self, day: date, language: str, zone: str = TEMPERATE) -> str:
        """Return one tip that changes every day."""
        tips = self.for_month(day.month, language, zone)
        return tips[day.toordinal() % len(tips)]
