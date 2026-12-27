"""Tests for the community: signing in and passing messages on."""

import json
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.moestuin.community import PATHS, server_address
from custom_components.moestuin.const import CONF_COMMUNITY_SERVER

SERVER = "http://harvestino.example"
GARDEN = "sensor.moestuin_my_garden"
SCRIPT = Path(__file__).parent.parent / "custom_components/moestuin/frontend/moestuin-community.js"


@pytest.fixture
async def opened(hass: HomeAssistant, entry) -> None:
    """A garden that uses a server with a community."""
    hass.config_entries.async_update_entry(entry, options={**entry.options, CONF_COMMUNITY_SERVER: f"{SERVER}/"})
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def ask(client, command: str, **data) -> dict:
    """Send a command and return the answer."""
    await client.send_json_auto_id({"type": f"moestuin/community/{command}", **data})
    return await client.receive_json()


async def sign_in(client, mock, token: str = "sleutel") -> None:
    """Sign in with a code."""
    mock.post(f"{SERVER}/v1/auth/verify", json={"token": token, "user": {"id": "1", "email": "sam@example.com"}})
    assert (await ask(client, "sign_in", email="sam@example.com", code="123456"))["success"]


def test_server_address() -> None:
    """Only web addresses are used, without a slash at the end."""
    assert server_address("https://harvestino.example/") == "https://harvestino.example"
    assert server_address(" http://192.168.1.5:8080 ") == "http://192.168.1.5:8080"
    for wrong in (None, "", "harvestino", "ftp://x.example", "http://", "https://a:b@x.example", "https://x.example?a=1", "http://[1"):
        assert server_address(wrong) is None


def test_paths() -> None:
    """Only the parts of the community that the card uses can be asked for."""
    for path in ("status", "posts", "posts/ab-1", "posts/ab-1/replies", "messages/x/thanks", "blocks/9"):
        assert PATHS.fullmatch(path)
    for path in ("moderation", "../me", "posts/../../me", "posts/a/b", "posts/a?x=1", "status\n", "messages/a%2Fb"):
        assert not PATHS.fullmatch(path)


async def test_closed_by_default(hass: HomeAssistant, hass_ws_client, entry) -> None:
    """Without a server there is no community, and nothing is sent."""
    assert hass.states.get(GARDEN).attributes["community"] is False
    client = await hass_ws_client(hass)
    for command, data in (("account", {}), ("call", {"method": "GET", "path": "status"})):
        assert (await ask(client, command, **data))["error"]["code"] == "community_closed"


async def test_sign_in_and_read(hass: HomeAssistant, hass_ws_client, opened, no_wikipedia, hass_storage) -> None:
    """The key stays in Home Assistant and goes along with every request."""
    assert hass.states.get(GARDEN).attributes["community"] is True
    client = await hass_ws_client(hass)
    assert (await ask(client, "account"))["result"] == {"email": None, "zone": "temperate"}
    assert (await ask(client, "call", method="GET", path="status"))["error"]["code"] == "signed_out"

    no_wikipedia.post(f"{SERVER}/v1/auth/request", status=204)
    assert (await ask(client, "request_code", email=" sam@example.com ", language="nl"))["success"]
    assert no_wikipedia.mock_calls[-1][2] == {"email": "sam@example.com", "language": "nl"}
    await sign_in(client, no_wikipedia)
    account = await ask(client, "account")
    assert account["result"]["email"] == "sam@example.com"
    assert "sleutel" not in json.dumps(account)
    assert "sleutel" in json.dumps(hass_storage["moestuin.community"])

    no_wikipedia.get(f"{SERVER}/v1/community/posts", json={"posts": [], "next": None})
    answer = await ask(client, "call", method="GET", path="posts", query={"show": "open", "q": "a&b=c"})
    assert answer["result"] == {"posts": [], "next": None}
    _, url, _, headers = no_wikipedia.mock_calls[-1]
    assert dict(url.query) == {"show": "open", "q": "a&b=c"}
    assert headers["Authorization"] == "Bearer sleutel"


async def test_refusals(hass: HomeAssistant, hass_ws_client, opened, no_wikipedia) -> None:
    """The card hears why something was refused."""
    client = await hass_ws_client(hass)
    no_wikipedia.post(f"{SERVER}/v1/auth/verify", status=400, json={"error": "wrong_code"})
    assert (await ask(client, "sign_in", email="sam@example.com", code="1"))["error"]["code"] == "wrong_code"
    no_wikipedia.clear_requests()
    await sign_in(client, no_wikipedia)
    no_wikipedia.post(f"{SERVER}/v1/community/posts", status=400, json={"error": "contact_details"})
    post = {"method": "POST", "path": "posts", "body": {"kind": "tip"}}
    assert (await ask(client, "call", **post))["error"]["code"] == "contact_details"
    no_wikipedia.get(f"{SERVER}/v1/community/status", exc=TimeoutError)
    assert (await ask(client, "call", method="GET", path="status"))["error"]["code"] == "offline"
    no_wikipedia.get(f"{SERVER}/v1/community/blocks", text="<html>")
    assert (await ask(client, "call", method="GET", path="blocks"))["error"]["code"] == "offline"
    assert (await ask(client, "call", method="GET", path="moderation"))["error"]["code"] == "invalid_format"


async def test_signed_out_by_the_server(hass: HomeAssistant, hass_ws_client, opened, no_wikipedia) -> None:
    """A key that no longer works is forgotten."""
    client = await hass_ws_client(hass)
    await sign_in(client, no_wikipedia)
    no_wikipedia.get(f"{SERVER}/v1/community/status", status=401, json={"error": "signed_out"})
    assert (await ask(client, "call", method="GET", path="status"))["error"]["code"] == "signed_out"
    assert (await ask(client, "account"))["result"]["email"] is None


async def test_sign_out(hass: HomeAssistant, hass_ws_client, opened, no_wikipedia) -> None:
    """Signing out also works while the server is away."""
    client = await hass_ws_client(hass)
    await sign_in(client, no_wikipedia)
    no_wikipedia.post(f"{SERVER}/v1/auth/logout", exc=TimeoutError)
    assert (await ask(client, "sign_out"))["success"]
    assert (await ask(client, "account"))["result"]["email"] is None


async def test_everybody_signs_in_apart(
    hass: HomeAssistant, hass_ws_client, hass_read_only_access_token, opened, no_wikipedia
) -> None:
    """Somebody else in the house does not see your account."""
    await sign_in(await hass_ws_client(hass), no_wikipedia)
    other = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ask(other, "account"))["result"]["email"] is None
    assert (await ask(other, "call", method="GET", path="status"))["error"]["code"] == "signed_out"


async def test_key_only_for_its_own_server(hass: HomeAssistant, hass_ws_client, entry, opened, no_wikipedia) -> None:
    """After moving to another server, the key is not sent there."""
    client = await hass_ws_client(hass)
    await sign_in(client, no_wikipedia)
    hass.config_entries.async_update_entry(entry, options={CONF_COMMUNITY_SERVER: "http://other.example"})
    assert (await ask(client, "account"))["result"]["email"] is None


async def test_options(hass: HomeAssistant, entry) -> None:
    """The address of the server is checked, and may stay empty."""
    async def save(**data):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        values = {"weather_entity": "weather.home", "language": "nl", **data}
        return await hass.config_entries.options.async_configure(flow["flow_id"], values)

    wrong = await save(**{CONF_COMMUNITY_SERVER: "harvestino"})
    assert wrong["type"] is FlowResultType.FORM
    assert wrong["errors"] == {CONF_COMMUNITY_SERVER: "bad_address"}
    assert (await save())["type"] is FlowResultType.CREATE_ENTRY
    assert (await save(**{CONF_COMMUNITY_SERVER: SERVER}))["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_texts() -> None:
    """Every text exists in four languages, and every text on the screen exists."""
    source = SCRIPT.read_text(encoding="utf-8")
    start = source.index("const TEXTS = ")
    texts = json.loads(
        subprocess.run(
            ["node", "-e", source[start : source.index("\n};", start) + 3] + "console.log(JSON.stringify(TEXTS))"],
            capture_output=True, text=True, check=True, timeout=30,
        ).stdout
    )
    for key, words in texts.items():
        assert len(words) == 4 and all(words), key
        assert len({tuple(re.findall(r"\{\d\}", word)) for word in words}) == 1, key
    assert set(re.findall(r'_t\("([a-z_]+)"', source)) <= texts.keys()
