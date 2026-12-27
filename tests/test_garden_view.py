"""Tests for the drawing of the garden (moestuin-garden-view.js)."""

import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

BASE = Path(__file__).parent.parent / "custom_components" / "moestuin"
VIEW = BASE / "frontend" / "moestuin-garden-view.js"
SHAPES = {"rosette", "cabbage", "kale", "feather", "strap", "grass", "fan", "corn", "needle", "squash", "tree", "vine", "tall", "bush", "cushion"}


def test_every_plant_has_a_look() -> None:
    """Every plant in the lists has a shape the drawing knows."""
    text = (BASE / "frontend" / "moestuin-garden-looks.js").read_text()
    looks = {m[1]: json.loads(m[2]) for m in re.finditer(r"^  (\w+): (\[.*\]),$", text, re.M)}
    plants = json.loads((BASE / "data" / "crops.json").read_text())["crops"]
    plants += json.loads((BASE / "data" / "guide.json").read_text())["crops"]
    assert {p["id"] for p in plants} == set(looks)
    for name, (shape, _palette, width, height, _options) in looks.items():
        assert shape in SHAPES, name
        assert width > 0 and height > 0, name


@pytest.fixture
def run_js():
    """Run a script that can use the view's functions."""
    if shutil.which("node") is None:
        pytest.skip("needs Node.js")

    def run(script: str):
        setup = """
          globalThis.HTMLElement = class {};
          globalThis.customElements = { get: () => true };
          const { lifeOf, layout } = await import(process.argv[1]);
          const iso = (day) => new Date(Math.round(day) * 864e5).toISOString().slice(0, 10);
          const day = (text) => Date.parse(text) / 864e5;
        """
        result = subprocess.run(
            ["node", "--input-type=module", "-e", setup + script, VIEW.as_uri()],
            capture_output=True, text=True, check=True, timeout=30,
        )
        return json.loads(result.stdout)

    return run


def test_life_of_a_plant(run_js) -> None:
    """A plant grows from its real date, and follows the calendar when it has none."""
    result = run_js("""
      const tomato = { months: { sow_indoors: [3, 4], sow_outdoors: [], plant_out: [5, 6], harvest: [7, 8, 9, 10] }, days: 120 };
      const leek = { months: { sow_outdoors: [4], plant_out: [6, 7], harvest: [1, 2, 3, 9, 10, 11, 12] }, days: 150 };
      const show = (l) => [iso(l.start), iso(l.ready), iso(l.end)];
      console.log(JSON.stringify({
        planted: show(lifeOf({ ...tomato, start: "2027-05-20" }, {}, day("2027-06-01"))),
        spring: show(lifeOf(tomato, {}, day("2027-03-01"))),
        december: show(lifeOf(tomato, {}, day("2026-12-27"))),
        leek: show(lifeOf(leek, {}, day("2027-05-01"))),
        overdue: show(lifeOf({ ...tomato, start: "2026-05-20" }, {}, day("2026-12-27"))),
      }));
    """)
    start, ready, end = result["planted"]
    assert start == "2027-05-20"
    assert "2027-07-01" <= ready < "2027-08-10"
    assert end == "2027-11-01"
    assert result["spring"][0].startswith("2027-05")
    assert result["december"][0].startswith("2027-05")
    assert result["leek"][0].startswith("2027-06") and result["leek"][2] == "2028-04-01"  # across the turn of the year
    assert result["overdue"][2] >= "2026-12-28"  # it stands there until you say it is gone


def test_layout_keeps_plants_apart(run_js) -> None:
    """Plants without a spot get one that is free; a saved spot stays."""
    result = run_js("""
      const bed = { width: 120, length: 300 };
      const patch = (id, sp, area) => ({ id, sp, row: sp, area, life: { start: 0, ready: 50, end: 90 } });
      const plain = ({ id, x, y, w, h, full }) => ({ id, x, y, w, h, full: Boolean(full) });
      console.log(JSON.stringify({
        fresh: layout(bed, [patch("a", 30), patch("b", 50), patch("c", 10)]).map(plain),
        saved: layout(bed, [patch("a", 30, { x: 5, y: 5, width: 110, length: 100 }), patch("b", 50), patch("c", 10)]).map(plain),
        shrunk: layout({ width: 60, length: 60 }, [patch("a", 30, { x: 200, y: 200, width: 90, length: 90 })]).map(plain),
      }));
    """)
    for patches in (result["fresh"], result["saved"]):
        for i, a in enumerate(patches):
            assert a["x"] >= 5 and a["y"] >= 5 and a["x"] + a["w"] <= 115.1 and a["y"] + a["h"] <= 295.1
            assert not a["full"]
            for b in patches[i + 1 :]:
                apart = (
                    a["x"] + a["w"] <= b["x"] + 0.01 or b["x"] + b["w"] <= a["x"] + 0.01
                    or a["y"] + a["h"] <= b["y"] + 0.01 or b["y"] + b["h"] <= a["y"] + 0.01
                )
                assert apart, (a, b)
    assert result["saved"][0] == {"id": "a", "x": 5, "y": 5, "w": 110, "h": 100, "full": False}
    assert result["shrunk"][0] == {"id": "a", "x": 5, "y": 5, "w": 50, "h": 50, "full": False}
