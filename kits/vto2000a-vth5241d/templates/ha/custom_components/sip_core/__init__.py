from .scoped_config import select_user_config
import logging
import copy
from pathlib import Path
from homeassistant.core import HomeAssistant
from homeassistant.components.http import StaticPathConfig
from aiohttp.web import Request, Response
from homeassistant.components.hassio.const import DOMAIN as HASSIO_DOMAIN
from homeassistant.components.hassio.handler import HassIO, get_supervisor_client
from homeassistant.helpers.http import HomeAssistantView
from homeassistant.config_entries import ConfigEntry
from .const import ASTERISK_ADDON_SLUG, DOMAIN, JS_FILENAME, JS_URL_PATH
from .resources import add_resources, remove_resources
from .defaults import sip_config
from homeassistant.components.http import KEY_HASS

logger = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up the SIP Core component."""

    logger.info("Registering SIP Core HTTP views")
    hass.http.register_view(SipCoreConfigView())
    hass.http.register_view(AsteriskIngressView())

    logger.info("Setting up SIP Core component")
    hass.data.setdefault(DOMAIN, {
        "data": config_entry.data,
        "options": {"sip_config": config_entry.options.get("sip_config", sip_config)},
        "entry_id": config_entry.entry_id,
    })
    logger.info(config_entry.entry_id)

    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                url_path=JS_URL_PATH,
                path=Path(__file__).parent / "www" / JS_FILENAME,
                cache_headers=True,
            ),
            StaticPathConfig(
                url_path="/sip_core_files/ringback-tone.mp3",
                path=Path(__file__).parent / "www" / "ringback-tone.mp3",
                cache_headers=True,
            ),
            StaticPathConfig(
                url_path="/sip_core_files/ring-tone.mp3",
                path=Path(__file__).parent / "www" / "ring-tone.mp3",
                cache_headers=True,
            ),
        ]
    )

    await add_resources(hass)

    config_entry.add_update_listener(update_listener)

    return True


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    logger.info("Unloading SIP Core component")
    hass.data.pop(DOMAIN, None)
    await remove_resources(hass)
    return True


async def update_listener(hass: HomeAssistant, config_entry: ConfigEntry):
    """Handle options update."""
    logger.info("SIP Core configuration updated")
    hass.data[DOMAIN]["options"]["sip_config"] = config_entry.options.get("sip_config")


def deep_update(base_dict, overrides):
    for key, value in overrides.items():
        if isinstance(value, dict) and key in base_dict and isinstance(base_dict[key], dict):
            deep_update(base_dict[key], value)
        else:
            base_dict[key] = value
    return base_dict


class SipCoreConfigView(HomeAssistantView):
    """View to serve SIP Core configuration."""

    url = "/api/sip-core/config"
    name = "api:sip-core:config"
    requires_auth = True

    async def get(self, request: Request):
        # TODO(review): verify with two real non-admin HA users before deployment.
        hass: HomeAssistant = request.app[KEY_HASS]
        user = request["hass_user"]
        try:
            config = hass.data[DOMAIN]["options"]["sip_config"]
            return self.json(select_user_config(config, user.id))
        except PermissionError:
            return self.json({"error": "No assigned SIP account"}, status_code=403)
        except (KeyError, ValueError, TypeError):
            return self.json({"error": "SIP configuration unavailable"}, status_code=503)


class AsteriskIngressView(HomeAssistantView):
    """View to handle Asterisk Add-on ingress."""

    url = "/api/sip-core/asterisk-ingress"
    name = "api:sip-core:asterisk-ingress"
    requires_auth = True

    async def get(self, request: Request) -> Response:
        hass: HomeAssistant = request.app[KEY_HASS]
        hassio: HassIO | None = hass.data.get(HASSIO_DOMAIN)
        if not hassio:
            return self.json({"error": "supervisor not available"}, status_code=503)

        supervisor_client = get_supervisor_client(hass)
        try:
            addon_info = await supervisor_client.addons.addon_info(ASTERISK_ADDON_SLUG)
            ingress_entry = addon_info.ingress_entry
            if not ingress_entry:
                raise ValueError("Ingress entry not found for Asterisk add-on")
            return self.json({"ingress_entry": ingress_entry})
        except Exception as err:
            logger.error(f"Error fetching Asterisk add-on info: {err}")
            return self.json({"error": "Failed to fetch add-on info"}, status_code=500)
