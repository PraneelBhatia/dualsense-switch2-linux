"""Authenticated Home Assistant panel for the local Linux controller bridge."""
import asyncio
import json
from pathlib import Path

import voluptuous as vol
from homeassistant.components import panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.helpers import config_validation as cv

DOMAIN = "controller_link"
CONFIG_SCHEMA = cv.empty_config_schema(DOMAIN)
ACTIONS = ["status", "pair", "reconnect", "stop", "test", "confirm", "receiver"]


@websocket_api.websocket_command({
    vol.Required("type"): "controller_link/control",
    vol.Required("action"): vol.In(ACTIONS),
})
@websocket_api.require_admin
@websocket_api.async_response
async def control(hass, connection, msg):
    try:
        async with asyncio.timeout(4):
            reader, writer = await asyncio.open_unix_connection(
                "/run/controller-link/control.sock")
            try:
                writer.write(json.dumps({"action": msg["action"]}).encode() + b"\n")
                await writer.drain()
                reply = json.loads(await reader.readline())
            finally:
                writer.close()
                await writer.wait_closed()
        if reply["ok"]:
            connection.send_result(msg["id"], reply["state"])
        else:
            connection.send_error(msg["id"], "bridge_action", reply["error"])
    except (OSError, ValueError, TimeoutError, KeyError):
        connection.send_error(msg["id"], "bridge_offline", "Host bridge unavailable. Check the controller-link user service on the Linux host.")


async def async_setup(hass, config):
    await hass.http.async_register_static_paths([StaticPathConfig(
        "/controller-link-assets", str(Path(__file__).parent / "static"), False)])
    websocket_api.async_register_command(hass, control)
    await panel_custom.async_register_panel(
        hass, frontend_url_path="controller-link", webcomponent_name="controller-link-panel",
        sidebar_title="Controller Link", sidebar_icon="mdi:gamepad-variant-outline",
        module_url="/controller-link-assets/panel.js", require_admin=True)
    return True
