"""Tests for the Min Renovasjon integration."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.min_renovasjon.const import DOMAIN

DATA = {
    "street_name": "Storgata",
    "street_code": "1234",
    "house_number": "1",
    "municipality_number": "0301",
    "app_key": "key",
}


@pytest.mark.freeze_time("2026-12-21 12:00:00+01:00")
async def test_user_flow_and_sensors(hass: HomeAssistant, api) -> None:
    """An address is found, picked, and gets one sensor per fraction."""
    await hass.config.async_set_time_zone("Europe/Oslo")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "Storgata 1"}
    )
    assert result["step_id"] == "select_address"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "0"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Storgata 1"
    await hass.async_block_till_done()

    rest = hass.states.get("sensor.storgata_1_restavfall")
    assert rest.state == "2"
    assert rest.attributes["next_collection"] == "2026-12-23"
    assert rest.attributes["unit_of_measurement"] == "d"
    assert hass.states.get("sensor.storgata_1_papir").state == "14"
    # Glass is a fraction of the municipality, but not collected here.
    assert hass.states.get("sensor.storgata_1_glass") is None


async def test_same_address_twice(hass: HomeAssistant, api) -> None:
    """The same address cannot be added twice."""
    for _ in range(2):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"address": "Storgata 1"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"address": "0"}
        )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_too_many_hits(hass: HomeAssistant, api) -> None:
    """A vague search asks for more detail."""
    api["search"].return_value = ([{}], 50)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"address": "Storgata"}
    )
    assert result["errors"] == {"base": "too_many_addresses"}


async def test_migration_keeps_entity_ids(hass: HomeAssistant, api) -> None:
    """Entries of earlier versions get unique ids per address."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="Min Renovasjon", data=DATA, version=1, minor_version=1
    )
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    old = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "bin_fraction_1",
        config_entry=entry,
        suggested_object_id="restavfall",
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert entry.minor_version == 2
    migrated = registry.async_get(old.entity_id)
    assert migrated.unique_id == f"{entry.entry_id}_1"
    assert hass.states.get("sensor.restavfall") is not None
