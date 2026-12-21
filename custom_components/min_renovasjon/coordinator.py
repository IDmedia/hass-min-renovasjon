"""Data update coordinator for the Min Renovasjon integration."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import MinRenovasjonClient, MinRenovasjonError
from .const import UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)

type MinRenovasjonConfigEntry = ConfigEntry[MinRenovasjonCoordinator]


@dataclass(slots=True)
class CollectionData:
    """The calendar and the fractions of an address."""

    calendar: list[dict[str, Any]]
    fractions: dict[Any, dict[str, Any]]


class MinRenovasjonCoordinator(DataUpdateCoordinator[CollectionData]):
    """Fetches the collection calendar of one address."""

    config_entry: MinRenovasjonConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: MinRenovasjonConfigEntry,
        client: MinRenovasjonClient,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="Min Renovasjon",
            update_interval=UPDATE_INTERVAL,
        )
        self.client = client

    async def _async_update_data(self) -> CollectionData:
        try:
            calendar = await self.client.async_get_calendar()
            fractions = await self.client.async_get_fractions()
        except MinRenovasjonError as err:
            raise UpdateFailed(str(err)) from err
        return CollectionData(
            calendar=calendar,
            fractions={f["Id"]: f for f in fractions if "Id" in f},
        )
