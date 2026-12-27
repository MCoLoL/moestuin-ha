"""Remember who did the work, so a family can see it in the diary."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from contextvars import ContextVar
from typing import Any

from homeassistant.core import Context, HomeAssistant, ServiceCall

LOGGED_BY: ContextVar[str | None] = ContextVar("moestuin_logged_by", default=None)


@asynccontextmanager
async def async_acting_as(hass: HomeAssistant, context: Context | None) -> AsyncIterator[None]:
    """Put the name of this user with every diary entry made inside this block.

    Automations have no user and Home Assistant's own accounts are not people: those stay anonymous.
    """
    user = await hass.auth.async_get_user(context.user_id) if context and context.user_id else None
    token = LOGGED_BY.set(user.name if user and not user.system_generated else None)
    try:
        yield
    finally:
        LOGGED_BY.reset(token)


def as_caller[T](hass: HomeAssistant, handler: Callable[[ServiceCall], Awaitable[T]]) -> Callable[[ServiceCall], Any]:
    """Run an action in the name of the user who called it."""

    async def handle(call: ServiceCall) -> T:
        async with async_acting_as(hass, call.context):
            return await handler(call)

    return handle
