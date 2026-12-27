"""Tests for the name behind a diary entry."""

import asyncio

from pytest_homeassistant_custom_component.common import MockUser

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import intent

from custom_components.moestuin.const import DOMAIN
from custom_components.moestuin.voice import INTENT_LOG



def _by(entry) -> list[tuple[str, str | None]]:
    return [(e["action"], e.get("by")) for p in entry.runtime_data.garden.plants for e in p.log]


async def _log(hass: HomeAssistant, action: str, user: MockUser | None) -> None:
    await hass.services.async_call(
        DOMAIN, "log_action", {"plant": "Tomaat", "action": action}, blocking=True,
        context=Context(user_id=user.id if user else None),
    )


async def test_entries_carry_the_name_of_who_did_it(hass: HomeAssistant, entry) -> None:
    """Every member of the family gets their own name; automations and the system stay anonymous."""
    sam = MockUser(name="Sam", is_owner=True).add_to_hass(hass)
    noor = MockUser(name="Noor").add_to_hass(hass)
    system = MockUser(name="Supervisor", system_generated=True).add_to_hass(hass)
    await _log(hass, "sow_indoors", sam)
    await _log(hass, "plant_out", noor)
    await _log(hass, "fertilize", None)
    await _log(hass, "water", system)
    assert _by(entry) == [("sow_indoors", "Sam"), ("plant_out", "Noor"), ("fertilize", None), ("water", None)]


async def test_names_do_not_mix_when_two_people_are_busy(hass: HomeAssistant, entry) -> None:
    """Two people recording at the same moment each keep their own name."""
    users = [MockUser(name=f"Gezinslid {n}").add_to_hass(hass) for n in range(4)]
    actions = ["fertilize", "water", "problem", "harvest"]
    await _log(hass, "plant_out", None)
    await asyncio.gather(*(_log(hass, action, user) for action, user in zip(actions, users)))
    assert dict(_by(entry)) == {"plant_out": None, **{a: u.name for a, u in zip(actions, users)}}


async def test_todo_list_and_voice(hass: HomeAssistant, entry) -> None:
    """Ticking off in the list and speaking count as well."""
    sam = MockUser(name="Sam", is_owner=True).add_to_hass(hass)
    await _log(hass, "plant_out", None)
    todo = next(s.entity_id for s in hass.states.async_all("todo"))
    await hass.services.async_call(
        "todo", "update_item", {"entity_id": todo, "item": "Tomaat", "status": "completed"},
        blocking=True, context=Context(user_id=sam.id),
    )
    assert _by(entry)[-1] == ("harvest", "Sam")
    await intent.async_handle(
        hass, DOMAIN, INTENT_LOG, {"action": {"value": "water"}, "plant": {"value": "Tomaat"}},
        context=Context(user_id=sam.id), language="nl",
    )
    assert _by(entry)[-1][1] == "Sam"


async def test_answer_to_a_question_has_a_name(hass: HomeAssistant, entry) -> None:
    """An answer about how a plant is doing says who gave it."""
    user = MockUser(name="Sam").add_to_hass(hass)
    await _log(hass, "plant_out", None)
    await hass.services.async_call(
        DOMAIN, "answer_checkup", {"plant": "Tomaat", "question": "growing", "answer": "good"},
        blocking=True, context=Context(user_id=user.id),
    )
    assert _by(entry) == [("plant_out", None), ("checkup", "Sam")]
