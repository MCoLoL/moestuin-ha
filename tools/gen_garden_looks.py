"""Write how every plant looks in the garden drawing (frontend/moestuin-garden-looks.js).

Each plant gets a shape, a palette of leaf colours, and an accent (fruit, flower, root, ear).
The fixed crop list is described by hand below. Encyclopedia plants follow from their
family and group, with the accent colour taken from their own watercolour icon.

Run: python tools/gen_garden_looks.py
"""
from __future__ import annotations

import collections
import colorsys
import json
from pathlib import Path
import re

BASE = Path(__file__).parent.parent / "custom_components" / "moestuin"
OUT = BASE / "frontend" / "moestuin-garden-looks.js"

# shape, palette, width cm, height cm, then options:
# edge = leaf edge, a = accent colour, m = what the accent is (ball, long, pod, flower, bloom, ear, root), r = accent size
RED, GREEN = "#d8354f", "g"
CROPS: dict[str, tuple] = {
    "tomato": ("vine", "g", 62, 160, {"edge": "lobe", "a": "#dd3b2c", "m": "ball", "r": 3.6}),
    "cucumber": ("vine", "g", 66, 150, {"edge": "palm", "a": "#2f6b2f", "m": "long"}),
    "gherkin": ("vine", "g", 60, 120, {"edge": "palm", "a": "#4c8a3a", "m": "long"}),
    "courgette": ("squash", "g", 108, 55, {"edge": "palm", "a": "#2f6a2c", "m": "long"}),
    "pumpkin": ("squash", "g", 150, 45, {"edge": "palm", "a": "#e47b22", "m": "ball", "r": 13}),
    "melon": ("squash", "g", 85, 35, {"edge": "palm", "a": "#d9c98a", "m": "ball", "r": 8}),
    "watermelon": ("squash", "g", 100, 35, {"edge": "lobe", "a": "#3f7d3a", "m": "ball", "r": 11}),
    "bell_pepper": ("bush", "d", 46, 58, {"a": "#e0452b", "m": "ball", "r": 4.6}),
    "chili_pepper": ("bush", "d", 42, 52, {"a": "#d9302a", "m": "pod"}),
    "eggplant": ("bush", "s", 55, 65, {"edge": "wave", "a": "#5b3070", "m": "ball", "r": 5.5}),
    "ground_cherry": ("bush", "g", 60, 70, {"edge": "wave", "a": "#eda13a", "m": "ball", "r": 2.8}),
    "potato": ("bush", "g", 44, 55, {"edge": "wave", "a": "#f3eef6", "m": "flower"}),
    "lettuce": ("rosette", "l", 31, 20, {"edge": "ruffle"}),
    "iceberg_lettuce": ("cabbage", "l", 31, 20, {"edge": "ruffle"}),
    "romaine": ("rosette", "g", 29, 30, {"edge": "wave"}),
    "frisee": ("rosette", "l", 32, 18, {"edge": "curl"}),
    "endive": ("rosette", "l", 33, 20, {"edge": "curl"}),
    "radicchio": ("cabbage", "r", 29, 18, {"edge": "wave"}),
    "chicory": ("rosette", "g", 18, 28, {"n": 5}),
    "spinach": ("rosette", "d", 18, 17, {"n": 5}),
    "nz_spinach": ("bush", "d", 62, 25, {}),
    "swiss_chard": ("rosette", "d", 36, 45, {"n": 6, "edge": "ruffle", "v": "#d8436a"}),
    "beetroot": ("rosette", "d", 24, 28, {"n": 4, "v": "#a8244f", "a": "#8f1f4b", "m": "root"}),
    "rocket": ("rosette", "g", 14, 17, {"n": 5, "edge": "lobe"}),
    "mizuna": ("rosette", "l", 24, 22, {"edge": "lobe"}),
    "lambs_lettuce": ("rosette", "d", 13, 8, {"n": 6}),
    "winter_purslane": ("rosette", "l", 16, 12, {"n": 6, "edge": "round"}),
    "summer_purslane": ("bush", "l", 18, 16, {}),
    "sorrel": ("rosette", "g", 28, 30, {"n": 7}),
    "pak_choi": ("rosette", "d", 26, 26, {"n": 7, "edge": "round", "v": "#eef3e2"}),
    "mustard": ("rosette", "l", 11, 15, {"n": 4}),
    "cress": ("rosette", "l", 5, 7, {"n": 4}),
    "watercress": ("bush", "d", 14, 12, {}),
    "alfalfa": ("bush", "g", 7, 25, {"a": "#8a5ab0", "m": "flower"}),
    "phacelia": ("feather", "g", 14, 45, {"a": "#8a80cc", "m": "flower"}),
    "turnip_greens": ("rosette", "g", 16, 22, {"n": 5}),
    "kale": ("kale", "b", 52, 66, {"edge": "curl"}),
    "cavolo_nero": ("kale", "k", 50, 75, {}),
    "brussels_sprouts": ("kale", "b", 56, 80, {"edge": "wave", "a": "#8fbf6a", "m": "ball", "r": 2.2}),
    "broccoli": ("cabbage", "b", 52, 45, {"edge": "wave", "a": "#3f7a45"}),
    "cauliflower": ("cabbage", "b", 60, 42, {"edge": "wave", "a": "#f6efd8"}),
    "romanesco": ("cabbage", "b", 60, 42, {"edge": "wave", "a": "#b9d65a"}),
    "cabbage": ("cabbage", "b", 54, 30, {"edge": "wave"}),
    "pointed_cabbage": ("cabbage", "l", 46, 34, {"edge": "wave"}),
    "red_cabbage": ("cabbage", "p", 54, 30, {"edge": "wave"}),
    "savoy_cabbage": ("cabbage", "d", 54, 30, {"edge": "ruffle", "a": "#a9cc6a"}),
    "chinese_cabbage": ("cabbage", "l", 36, 36, {"edge": "ruffle"}),
    "kohlrabi": ("rosette", "b", 32, 32, {"n": 6, "a": "#a9cf86", "m": "root"}),
    "radish": ("rosette", "g", 11, 11, {"n": 4, "a": RED, "m": "root"}),
    "daikon": ("rosette", "g", 28, 28, {"n": 7, "edge": "lobe", "a": "#f4f0e2", "m": "root"}),
    "turnip": ("rosette", "g", 24, 26, {"n": 5, "a": "#9a4a9a", "m": "root"}),
    "horseradish": ("rosette", "g", 52, 60, {"n": 7, "edge": "wave"}),
    "carrot": ("feather", "g", 19, 28, {"a": "#ec7d2b", "m": "root"}),
    "parsnip": ("rosette", "g", 24, 36, {"n": 6, "edge": "lobe", "a": "#efe2b5", "m": "root"}),
    "hamburg_parsley": ("rosette", "g", 18, 28, {"n": 6, "edge": "lobe", "a": "#efe2b5", "m": "root"}),
    "celeriac": ("rosette", "d", 40, 38, {"n": 8, "edge": "lobe", "a": "#d9c9a0", "m": "root"}),
    "celery": ("rosette", "l", 30, 42, {"n": 7, "edge": "lobe"}),
    "leaf_celery": ("bush", "g", 22, 30, {"edge": "lobe"}),
    "salsify": ("strap", "g", 16, 32, {}),
    "fennel": ("feather", "l", 36, 60, {"a": "#dfeccb", "m": "root", "r": 4.5}),
    "dill": ("feather", "g", 24, 70, {"a": "#e8cf3a", "m": "flower"}),
    "chervil": ("feather", "l", 16, 25, {}),
    "coriander": ("bush", "l", 18, 32, {"edge": "lobe"}),
    "parsley": ("bush", "g", 21, 24, {"edge": "lobe"}),
    "lovage": ("bush", "d", 62, 120, {"edge": "lobe"}),
    "leek": ("fan", "b", 33, 52, {"a": "#eef0dc", "m": "root"}),
    "onion": ("strap", "b", 19, 38, {"a": "#cf9440", "m": "root"}),
    "onion_seed": ("strap", "b", 19, 38, {"a": "#cf9440", "m": "root"}),
    "red_onion": ("strap", "b", 19, 38, {"a": "#8e2a5a", "m": "root"}),
    "shallot": ("strap", "b", 19, 30, {"a": "#b9774a", "m": "root"}),
    "spring_onion": ("strap", "b", 12, 34, {"a": "#f4f0e2", "m": "root"}),
    "garlic": ("fan", "g", 22, 48, {"a": "#f4efe2", "m": "root"}),
    "chives": ("strap", "g", 20, 25, {"n": 14, "a": "#b088cc", "m": "flower"}),
    "garlic_chives": ("strap", "g", 20, 32, {"n": 12, "a": "#fbf8ee", "m": "flower"}),
    "wild_garlic": ("rosette", "g", 22, 26, {"n": 5, "a": "#fbfaf2", "m": "flower"}),
    "pea": ("vine", "l", 22, 110, {"edge": "round", "a": "#7fb84a", "m": "pod", "f": "#fbf8f0"}),
    "snow_pea": ("vine", "l", 22, 120, {"edge": "round", "a": "#8cc458", "m": "pod", "f": "#c06aa8"}),
    "marrowfat_pea": ("vine", "l", 22, 120, {"edge": "round", "a": "#7fae4a", "m": "pod", "f": "#c06aa8"}),
    "broad_bean": ("bush", "s", 30, 90, {"a": "#6fa845", "m": "pod", "f": "#fbf8f0"}),
    "green_bean": ("bush", "g", 30, 40, {"big": 1.2, "a": "#7fb343", "m": "pod"}),
    "runner_bean": ("vine", "g", 34, 180, {"a": "#6fa845", "m": "pod", "f": "#e2412f"}),
    "sweet_corn": ("corn", "g", 62, 180, {"a": "#f4c43c", "m": "ear"}),
    "strawberry": ("bush", "d", 36, 18, {"big": 1.15, "edge": "saw", "a": "#dc2f33", "m": "ball", "r": 2.3, "f": "#fffaf0", "p": 1}),
    "rhubarb": ("squash", "g", 105, 60, {"edge": "wave", "v": "#d0455a", "p": 1}),
    "asparagus": ("feather", "l", 45, 110, {"p": 1}),
    "artichoke": ("rosette", "s", 95, 90, {"n": 8, "edge": "lobe", "a": "#8a6aa0", "m": "ball", "r": 6, "p": 1}),
    "jerusalem_artichoke": ("tall", "g", 55, 190, {"a": "#f6c021", "m": "bloom", "r": 6}),
    "oca": ("bush", "g", 40, 25, {"edge": "round"}),
    "basil": ("bush", "l", 25, 30, {"big": 1.25}),
    "shiso": ("bush", "p", 32, 50, {"edge": "saw"}),
    "stevia": ("bush", "g", 38, 45, {}),
    "lemon_verbena": ("bush", "l", 55, 80, {"p": 1}),
    "thyme": ("cushion", "s", 27, 16, {"a": "#d79ac4", "m": "flower", "p": 1}),
    "oregano": ("cushion", "g", 32, 28, {"a": "#d48ac0", "m": "flower", "p": 1}),
    "marjoram": ("cushion", "s", 26, 24, {"a": "#f3e6ee", "m": "flower"}),
    "savory": ("cushion", "g", 26, 28, {"a": "#f0c4dc", "m": "flower"}),
    "hyssop": ("needle", "g", 40, 45, {"a": "#5f6fc4", "m": "flower", "p": 1}),
    "sage": ("bush", "s", 42, 42, {"a": "#8f7ac4", "m": "flower", "p": 1}),
    "rosemary": ("needle", "s", 46, 52, {"a": "#8a8fd0", "m": "flower", "p": 1}),
    "lavender": ("needle", "s", 42, 48, {"a": "#8468b8", "m": "flower", "p": 1}),
    "curry_plant": ("needle", "s", 40, 38, {"a": "#f0c83a", "m": "flower", "p": 1}),
    "mint": ("bush", "g", 42, 38, {"edge": "saw", "p": 1}),
    "lemon_balm": ("bush", "l", 42, 45, {"edge": "saw", "p": 1}),
    "tarragon": ("strap", "g", 45, 65, {"n": 16, "p": 1}),
    "bay_laurel": ("tree", "d", 80, 150, {"p": 1}),
    "salad_burnet": ("rosette", "g", 30, 24, {"n": 8, "edge": "saw", "p": 1}),
    "lemongrass": ("grass", "l", 60, 80, {}),
    "borage": ("bush", "s", 45, 60, {"big": 1.2, "a": "#4f74d0", "m": "bloom", "r": 2.8}),
    "nasturtium": ("bush", "l", 42, 24, {"edge": "round", "a": "#f07d22", "m": "bloom", "r": 3.6}),
    "chamomile": ("feather", "g", 28, 42, {"a": "#fdfdf6", "m": "flower"}),
    "calendula": ("bush", "g", 32, 38, {"a": "#f2962a", "m": "bloom", "r": 3.6}),
}

CLIMBERS = {
    "grape", "kiwi", "kiwiberry", "hop", "passionflower", "passion_fruit", "akebia", "schisandra", "butterfly_pea",
    "sugar_snap", "yardlong_bean", "lablab", "winged_bean", "chinese_yam", "malabar_spinach", "mashua", "cucamelon",
    "achocha", "bitter_melon", "loofah", "kiwano", "chayote", "bottle_gourd", "snake_gourd", "angled_luffa",
    "west_indian_gherkin", "lima_bean", "groundnut", "jasmine", "jicama", "grass_pea",
}
FEATHER = {"cumin", "caraway", "anise", "bronze_fennel", "ajowan", "root_chervil", "sweet_cicely", "nigella", "cosmos", "roman_chamomile", "agretti", "southernwood"}
ANNUAL_MINTS = {"chia", "crosne", "perilla"}
SILVER = {"white_sage", "wormwood", "southernwood", "olive", "elaeagnus", "sea_buckthorn", "oyster_leaf", "sea_kale", "mugwort", "costmary", "cardoon", "curry_plant"}
PERENNIAL_FAMILIES = {
    "rosaceae", "rutaceae", "ericaceae", "grossulariaceae", "myrtaceae", "moraceae", "actinidiaceae", "vitaceae", "lamiaceae",
    "elaeagnaceae", "oleaceae", "juglandaceae", "fagaceae", "betulaceae", "cornaceae", "ebenaceae", "theaceae", "cupressaceae",
}


# Flowers with white petals: their icon says more about the yellow heart.
WHITE = {
    "english_daisy", "oxeye_daisy", "chickweed", "sweet_alyssum", "sweet_woodruff", "jasmine", "elder", "roman_chamomile",
    "spurrey", "makrut_lime", "caraway", "anise", "cumin", "white_clover", "ground_elder",
}


def not_green(icon: str) -> str | None:
    """Return the colour of the fruit or flower in an icon: the most used colour that is not a leaf."""
    svg = (BASE / "frontend" / "icons" / f"{icon}.svg").read_text()
    found: collections.Counter[str] = collections.Counter()
    for colour in re.findall(r'fill="url\(#w([0-9a-f]{6})\)"', svg):
        hue, sat, val = colorsys.rgb_to_hsv(*(int(colour[i : i + 2], 16) / 255 for i in (0, 2, 4)))
        if 65 / 360 < hue < 170 / 360 and sat > 0.12:
            continue  # leaf
        # Bright colours say more about a plant than its pale washes and dark pips.
        found[colour] += 1 + 3 * sat * val
    return f"#{found.most_common(1)[0][0]}" if found else None


def guide_look(plant: dict) -> tuple:
    """Return the look of an encyclopedia plant."""
    pid, family, spacing, groups = plant["id"], plant["family"], plant["spacing_cm"], plant["groups"]
    icon = plant["icon"]
    perennial = {"p": 1} if family in PERENNIAL_FAMILIES and pid not in ANNUAL_MINTS and not pid.endswith("basil") else {}
    if icon in CROPS and icon != pid and pid not in CLIMBERS and pid not in FEATHER:
        shape, palette, width, height, extra = CROPS[icon]
        accent = not_green(icon) if pid in {"purple_basil"} else None
        if pid == "purple_basil":
            palette = "p"
        return shape, palette, min(width, round(spacing * 1.6) + 8), height, {**extra, **({"a": accent} if accent else {})}
    accent = "#fdfbf3" if pid in WHITE else "#7d9fe0" if pid == "nigella" else not_green(icon)
    palette = "s" if pid in SILVER else "g"
    fruit = {"a": accent, "m": "ball", "r": 3} if accent else {}
    bloom = {"a": accent, "m": "bloom", "r": 3.4} if accent else {}
    small = {"a": accent, "m": "flower"} if accent else {}
    if pid in CLIMBERS:
        ball = "fruit" in groups
        return "vine", palette, min(70, spacing + 15), 170, {**(fruit if ball else small), "edge": "palm" if family in {"cucurbitaceae", "vitaceae", "cannabaceae"} else "", **perennial}
    if family == "cucurbitaceae":
        return "squash", "g", min(150, spacing), 45, {"edge": "palm", "a": accent or "#8fb06a", "m": "ball", "r": 10}
    if family == "poaceae" or family == "pandanaceae":
        return "grass", "l", max(9, min(45, spacing + 5)), 95 if "field" in groups else 60, {"a": accent, "m": "ear"} if accent else {}
    if spacing >= 200 or family in {"rutaceae", "cupressaceae"} or pid in {"quince", "guava", "strawberry_guava", "pomegranate", "papaya", "feijoa", "moringa", "tamarillo", "chinese_toon", "lemon_blossom", "tea"}:
        size = min(260, max(90, spacing))
        kind = bloom if "flower" in groups else fruit
        return "tree", palette, size, min(230, size + 30), {**kind, "r": round(max(5, size * 0.032), 1), "p": 1}
    if pid in FEATHER:
        return "feather", palette, spacing + 8, 45, small
    if family == "amaryllidaceae":
        return "strap", "b", spacing + 4, 36, small
    if family in {"asparagaceae", "iridaceae", "asphodelaceae"}:
        return "strap", "g", spacing + 5, 35, {**bloom, "p": 1}
    if "flower" in groups and "herb" not in groups:
        tall = pid in {"sunflower", "hollyhock"}
        return "tall" if tall else "bush", palette, spacing + 6, 180 if tall else min(90, 18 + spacing), {**bloom, "r": 9 if tall else 3.6, **perennial}
    if family == "brassicaceae" and "field" not in groups:
        return "rosette", "g", spacing + 5, 26, {"n": 6, "edge": "lobe"}
    if "field" in groups:
        return "bush", palette, max(8, spacing + 5), 70 if spacing >= 10 else 40, small
    if "fruit" in groups:
        return "bush", palette, min(110, spacing), min(130, 25 + spacing), {**fruit, "r": round(max(2.5, min(4, spacing * 0.035)), 1), **perennial}
    if family == "zingiberaceae" or family == "araceae":
        return "grass" if family == "zingiberaceae" else "squash", "g", spacing + 10, 80, {}
    if spacing <= 20:
        return "bush", palette, spacing + 5, 22, {**small, **perennial}
    return "bush", palette, spacing + 6, min(110, 20 + spacing), {**small, **perennial}


def main() -> None:
    crops = [c["id"] for c in json.loads((BASE / "data" / "crops.json").read_text())["crops"]]
    missing = set(crops) - set(CROPS)
    assert not missing, missing
    looks = {crop: CROPS[crop] for crop in crops}
    for plant in json.loads((BASE / "data" / "guide.json").read_text())["crops"]:
        looks[plant["id"]] = guide_look(plant)
    lines = []
    for key, (shape, palette, width, height, extra) in looks.items():
        options = {k: v for k, v in extra.items() if v not in ("", None)}
        lines.append(f"  {key}: {json.dumps([shape, palette, width, height, options], separators=(',', ':'))},")
    OUT.write_text(
        "// Generated by tools/gen_garden_looks.py; do not edit by hand.\n"
        "// Per plant: shape, leaf palette, width and height in cm when full-grown, and options.\n"
        "export const LOOKS = {\n" + "\n".join(lines) + "\n};\n"
    )
    print(len(looks), "looks,", OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
