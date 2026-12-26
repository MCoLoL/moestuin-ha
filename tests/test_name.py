"""The app is called Harvestino; only the technical names still say moestuin."""

import json
import re
from pathlib import Path

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.moestuin.const import CONF_LANGUAGE, DOMAIN

ROOT = Path(__file__).parent.parent
COMPONENT = ROOT / "custom_components" / "moestuin"
# "Moestuin klaarzetten" is Dutch for setting up a vegetable garden, not the name of the app.
OLD_NAME = re.compile(r"\bMoestuin\b(?! klaarzetten)")


def _old_entry(title: str) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title=title, data={CONF_LANGUAGE: "en", CONF_LATITUDE: 52.09, CONF_LONGITUDE: 5.12}
    )


async def test_existing_garden_gets_the_new_name(hass: HomeAssistant) -> None:
    """An existing garden shows the new name and keeps its entity ids, so automations still work."""
    entry = _old_entry("Moestuin")
    entry.add_to_hass(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, entry.entry_id)}, name="Moestuin"
    )
    er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, f"{entry.entry_id}_garden", config_entry=entry, suggested_object_id="moestuin_my_garden"
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.title == "Harvestino"
    assert dr.async_get(hass).async_get_device({(DOMAIN, entry.entry_id)}).name == "Harvestino"
    assert hass.states.get("sensor.moestuin_my_garden").attributes["friendly_name"] == "Harvestino My garden"
    assert hass.states.get("sensor.harvestino_my_garden") is None


async def test_own_title_stays(hass: HomeAssistant) -> None:
    """A title the user chose is not changed."""
    entry = _old_entry("Volkstuin")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.title == "Volkstuin"


def test_old_name_is_gone_from_texts() -> None:
    """New texts use the name Harvestino."""
    assert json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))["name"] == "Harvestino"
    assert json.loads((ROOT / "hacs.json").read_text(encoding="utf-8"))["name"] == "Harvestino"
    files = [f for f in COMPONENT.rglob("*") if f.suffix in {".py", ".js", ".json", ".yaml"} and f.name != "const.py"]
    found = [
        f"{file.relative_to(ROOT)}:{number}"
        for file in files
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1)
        if OLD_NAME.search(line)
    ]
    assert not found
