"""The texts of the step by step guide, and how deep and how long the seeds of a crop go."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

DATA_FILE = Path(__file__).parent / "data" / "steps.json"


@dataclass(slots=True)
class Steps:
    """The texts of the steps and what is needed to fill them in."""

    steps: dict[str, dict[str, Any]]
    weekly: dict[str, dict[str, Any]]
    seed: dict[str, list[float]]  # crop: sowing depth in cm, first and last day of germination
    big_seed: frozenset[str]
    plant_depth: dict[str, str]
    special: dict[str, dict[str, dict[str, str]]]
    only_special: dict[str, list[str]]
    own_depth: frozenset[str]
    signs: dict[str, dict[str, str]]
    sign_of: dict[str, str]

    @classmethod
    def load(cls, path: Path = DATA_FILE) -> Steps:
        """Load the steps from disk. Blocking: run it in the executor."""
        with path.open(encoding="utf-8") as file:
            raw = json.load(file)
        return cls(
            **{
                **raw,
                "big_seed": frozenset(raw["big_seed"]),
                "own_depth": frozenset(raw["own_depth"]),
            }
        )

    def ripe(self, crop_id: str | None, groups: Collection[str] = (), kind: str | None = None) -> dict[str, str]:
        """Return how to see that a crop can be harvested."""
        if (sign := self.sign_of.get(crop_id or "")) is None:
            if "fruit" in groups:
                sign = "fruit"
            elif "herb" in groups and kind != "tuber":
                sign = "herb"  # also when it has pretty flowers: it is grown for its leaves
            elif "flower" in groups and "vegetable" not in groups:
                sign = "flower"
            else:
                sign = "tuber" if kind == "tuber" else "default"
        return self.signs[sign]
