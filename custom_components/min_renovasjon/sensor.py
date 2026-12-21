"""Sensors of the Min Renovasjon integration: one per waste fraction."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import CONF_HOUSE_NUMBER, CONF_STREET_NAME, DOMAIN
from .coordinator import MinRenovasjonConfigEntry, MinRenovasjonCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: MinRenovasjonConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one sensor per fraction collected at the address."""
    coordinator = entry.runtime_data
    async_add_entities(
        FractionSensor(coordinator, entry, item["FraksjonId"])
        for item in coordinator.data.calendar
        if item.get("FraksjonId") in coordinator.data.fractions
    )


def _parse_dates(values: list[str]) -> list[date]:
    dates = []
    for value in values:
        try:
            dates.append(datetime.strptime(value, "%Y-%m-%dT%H:%M:%S").date())
        except (TypeError, ValueError):
            continue
    return sorted(dates)


class FractionSensor(CoordinatorEntity[MinRenovasjonCoordinator], SensorEntity):
    """Days until the next collection of one fraction."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:trash-can"
    _attr_native_unit_of_measurement = UnitOfTime.DAYS

    def __init__(
        self,
        coordinator: MinRenovasjonCoordinator,
        entry: MinRenovasjonConfigEntry,
        fraction_id: Any,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._fraction_id = fraction_id
        fraction = coordinator.data.fractions[fraction_id]
        self._attr_name = fraction.get("Navn", "Unknown Bin")
        self._attr_unique_id = f"{entry.entry_id}_{fraction_id}"
        address = f"{entry.data[CONF_STREET_NAME]} {entry.data[CONF_HOUSE_NUMBER]}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title if entry.title != "Min Renovasjon" else address,
            manufacturer="Norkart",
            model="Min Renovasjon",
            entry_type=DeviceEntryType.SERVICE,
        )

    def _raw_dates(self) -> list[str]:
        item = next(
            (
                i
                for i in self.coordinator.data.calendar
                if i.get("FraksjonId") == self._fraction_id
            ),
            None,
        )
        return (item or {}).get("Tommedatoer") or []

    def _next_date(self) -> date | None:
        today = dt_util.now().date()
        return next((d for d in _parse_dates(self._raw_dates()) if d >= today), None)

    @property
    def native_value(self) -> int | None:
        """Return the number of days until the next collection."""
        if (next_date := self._next_date()) is None:
            return None
        return (next_date - dt_util.now().date()).days

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the collection dates and the fraction."""
        fraction = self.coordinator.data.fractions.get(self._fraction_id, {})
        next_date = self._next_date()
        return {
            "FractionId": self._fraction_id,
            "Name": fraction.get("Navn"),
            "CollectionDates": self._raw_dates(),
            "FractionIcon": fraction.get("NorkartStandardFraksjonIkon"),
            "next_collection": next_date.isoformat() if next_date else None,
        }
