"""The Min Renovasjon integration."""

from __future__ import annotations

import logging

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import MinRenovasjonClient
from .const import (
    CONF_APP_KEY,
    CONF_HOUSE_NUMBER,
    CONF_MUNICIPALITY_NUMBER,
    CONF_STREET_CODE,
    CONF_STREET_NAME,
    DEFAULT_APP_KEY,
)
from .coordinator import MinRenovasjonConfigEntry, MinRenovasjonCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(
    hass: HomeAssistant, entry: MinRenovasjonConfigEntry
) -> bool:
    """Set up Min Renovasjon from a config entry."""
    data = entry.data
    client = MinRenovasjonClient(
        async_get_clientsession(hass),
        municipality_number=data[CONF_MUNICIPALITY_NUMBER],
        street_name=data[CONF_STREET_NAME],
        street_code=data[CONF_STREET_CODE],
        house_number=data[CONF_HOUSE_NUMBER],
        app_key=data.get(CONF_APP_KEY, DEFAULT_APP_KEY),
    )
    coordinator = MinRenovasjonCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: MinRenovasjonConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_migrate_entry(
    hass: HomeAssistant, entry: MinRenovasjonConfigEntry
) -> bool:
    """Migrate old config entries."""
    if entry.version > 1:
        return False

    if entry.minor_version < 2:
        # Unique ids were "bin_fraction_<id>", which clashed between two
        # addresses. Prefix them with the entry, keeping the entity ids.
        @callback
        def _update(entity: er.RegistryEntry) -> dict[str, str] | None:
            if entity.unique_id.startswith("bin_fraction_"):
                fraction = entity.unique_id.removeprefix("bin_fraction_")
                return {"new_unique_id": f"{entry.entry_id}_{fraction}"}
            return None

        await er.async_migrate_entries(hass, entry.entry_id, _update)
        hass.config_entries.async_update_entry(entry, minor_version=2)
        _LOGGER.debug("Migrated %s to version 1.2", entry.title)
    return True
