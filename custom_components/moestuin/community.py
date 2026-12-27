"""The Harvestino community: read and share experiences with other gardeners.

Only somebody who opens the community signs in, with the same account as on the website. Everything
else keeps working without an account. Every Home Assistant user signs in for themselves. The
messages go through Home Assistant, so the key to the account never reaches the browser.
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import urlsplit

import aiohttp
import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .const import COMMUNITY_URL, CONF_COMMUNITY_SERVER, DOMAIN

if TYPE_CHECKING:
    from .data import MoestuinData

_LOGGER = logging.getLogger(__name__)

DATA_COMMUNITY: Final = f"{DOMAIN}_community"
STORAGE_KEY: Final = f"{DOMAIN}.community"
TIMEOUT: Final = aiohttp.ClientTimeout(total=20)

_ID = r"[A-Za-z0-9-]{1,64}"
# Checking the messages of others happens on the website, so that path is not here.
PATHS: Final = re.compile(
    rf"status|me|seen|posts|blocks|posts/{_ID}|posts/{_ID}/(replies|answer)"
    rf"|messages/{_ID}|messages/{_ID}/(thanks|report)|blocks/{_ID}"
)


class CommunityError(Exception):
    """The server refused something; the message is its code."""


def server_address(value: object) -> str | None:
    """Return the start of every address on the server, or None when it is not a web address."""
    text = str(value or "").strip().rstrip("/")
    try:
        parts = urlsplit(text)
        valid = parts.scheme in ("http", "https") and bool(parts.hostname) and not (parts.query or parts.fragment)
    except ValueError:
        return None
    return text if valid and parts.username is None else None


class Community:
    """The connection to the community, and who signed in."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize without anybody signed in."""
        self._hass = hass
        self._store: Store[dict[str, dict[str, str]]] = Store(hass, 1, STORAGE_KEY, private=True)
        self._accounts: dict[str, dict[str, str]] = {}

    async def async_load(self) -> None:
        """Read who signed in."""
        self._accounts = await self._store.async_load() or {}

    def account(self, user_id: str, server: str) -> dict[str, str] | None:
        """Return the account of a Home Assistant user. A key is only good for its own server."""
        account = self._accounts.get(user_id)
        return account if account and account["server"] == server else None

    async def _async_request(
        self, server: str, method: str, path: str, token: str | None = None,
        query: dict[str, str] | None = None, body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            async with async_get_clientsession(self._hass).request(
                method, f"{server}/v1/{path}", params=query or {}, json=body, headers=headers,
                timeout=TIMEOUT, allow_redirects=False,
            ) as resp:
                if resp.status == 204:
                    return {}
                answer = await resp.json(content_type=None)
                status = resp.status
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            _LOGGER.debug("The community did not answer: %s", err)
            raise CommunityError("offline") from err
        if not isinstance(answer, dict):
            raise CommunityError("server_error")
        if 200 <= status < 300:
            return answer
        if status == 401:
            raise CommunityError("signed_out")
        raise CommunityError(str(answer.get("error") or "server_error"))

    async def async_request_code(self, server: str, email: str, language: str) -> None:
        """Have a code sent to an email address."""
        await self._async_request(server, "POST", "auth/request", body={"email": email, "language": language})

    async def async_sign_in(self, server: str, user_id: str, email: str, code: str) -> None:
        """Sign in with the code from the email."""
        answer = await self._async_request(
            server, "POST", "auth/verify", body={"email": email, "code": code, "device": "Home Assistant"}
        )
        self._accounts[user_id] = {"server": server, "email": email, "token": answer["token"]}
        await self._store.async_save(self._accounts)

    async def async_forget(self, user_id: str) -> None:
        """Forget the account of a Home Assistant user."""
        if self._accounts.pop(user_id, None):
            await self._store.async_save(self._accounts)

    async def async_sign_out(self, server: str, user_id: str) -> None:
        """Sign out here, and on the server when it can be reached."""
        account = self.account(user_id, server)
        await self.async_forget(user_id)
        if account:
            try:
                await self._async_request(server, "POST", "auth/logout", account["token"])
            except CommunityError as err:
                _LOGGER.debug("Signed out here only: %s", err)

    async def async_call(
        self, server: str, user_id: str, method: str, path: str,
        query: dict[str, str] | None = None, body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Read or change something in the community for a signed-in user."""
        if (account := self.account(user_id, server)) is None:
            raise CommunityError("signed_out")
        try:
            return await self._async_request(server, method, f"community/{path}", account["token"], query, body)
        except CommunityError as err:
            if str(err) == "signed_out":
                await self.async_forget(user_id)
            raise


def garden_server(data: MoestuinData) -> str | None:
    """Return the server a garden uses; None while there is no community."""
    return server_address(data.option(CONF_COMMUNITY_SERVER) or COMMUNITY_URL)


def community_server(hass: HomeAssistant) -> str | None:
    """Return the server of the loaded garden."""
    entry = next((e for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED), None)
    return garden_server(entry.runtime_data) if entry else None


async def async_register_community(hass: HomeAssistant) -> None:
    """Register the websocket commands of the community."""
    community = Community(hass)
    await community.async_load()
    hass.data[DATA_COMMUNITY] = community
    for command in (ws_account, ws_request_code, ws_sign_in, ws_sign_out, ws_call):
        websocket_api.async_register_command(hass, command)


def _server(hass: HomeAssistant) -> str:
    if (server := community_server(hass)) is None:
        raise CommunityError("community_closed")
    return server


@websocket_api.websocket_command({vol.Required("type"): "moestuin/community/account"})
@websocket_api.async_response
async def ws_account(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Tell who signed in, and the region of the garden."""
    if (server := community_server(hass)) is None:
        connection.send_error(msg["id"], "community_closed", "community_closed")
        return
    account = hass.data[DATA_COMMUNITY].account(connection.user.id, server)
    zone = hass.config_entries.async_loaded_entries(DOMAIN)[0].runtime_data.crops.zone
    connection.send_result(msg["id"], {"email": account and account["email"], "zone": zone})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "moestuin/community/request_code",
        vol.Required("email"): vol.All(str, vol.Strip, vol.Length(min=3, max=254)),
        vol.Required("language"): vol.All(str, vol.Length(max=5)),
    }
)
@websocket_api.async_response
async def ws_request_code(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Send a code to an email address."""
    try:
        await hass.data[DATA_COMMUNITY].async_request_code(_server(hass), msg["email"], msg["language"])
    except CommunityError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "moestuin/community/sign_in",
        vol.Required("email"): vol.All(str, vol.Strip, vol.Length(min=3, max=254)),
        vol.Required("code"): vol.All(str, vol.Strip, vol.Length(min=1, max=12)),
    }
)
@websocket_api.async_response
async def ws_sign_in(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Sign the Home Assistant user in with a code."""
    try:
        await hass.data[DATA_COMMUNITY].async_sign_in(_server(hass), connection.user.id, msg["email"], msg["code"])
    except CommunityError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): "moestuin/community/sign_out"})
@websocket_api.async_response
async def ws_sign_out(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Sign the Home Assistant user out."""
    try:
        await hass.data[DATA_COMMUNITY].async_sign_out(_server(hass), connection.user.id)
    except CommunityError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): "moestuin/community/call",
        vol.Required("method"): vol.In(["GET", "POST", "PUT", "DELETE"]),
        vol.Required("path"): vol.All(str, lambda path: path if PATHS.fullmatch(path) else _refuse(path)),
        vol.Optional("query"): {str: str},
        vol.Optional("body"): dict,
    }
)
@websocket_api.async_response
async def ws_call(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Read or change something in the community."""
    try:
        answer = await hass.data[DATA_COMMUNITY].async_call(
            _server(hass), connection.user.id, msg["method"], msg["path"], msg.get("query"), msg.get("body")
        )
    except CommunityError as err:
        connection.send_error(msg["id"], str(err), str(err))
        return
    connection.send_result(msg["id"], answer)


def _refuse(path: str) -> str:
    raise vol.Invalid(f"Unknown part of the community: {path}")
