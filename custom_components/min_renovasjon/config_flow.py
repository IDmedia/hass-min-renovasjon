"""Config flow for the Min Renovasjon integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)
import voluptuous as vol

from .api import (
    MAX_ADDRESS_HITS,
    MinRenovasjonClient,
    MinRenovasjonError,
    async_search_addresses,
)
from .const import (
    CONF_APP_KEY,
    CONF_HOUSE_NUMBER,
    CONF_MUNICIPALITY_NUMBER,
    CONF_STREET_CODE,
    CONF_STREET_NAME,
    DEFAULT_APP_KEY,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

CONF_ADDRESS = "address"
CONF_NEW_SEARCH = "new_search"


def _label(address: dict[str, Any]) -> str:
    return (
        f"{address['adressenavn']} {address['nummer']}, "
        f"{address['postnummer']} {address['poststed']}"
    )


class MinRenovasjonConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Min Renovasjon."""

    VERSION = 1
    MINOR_VERSION = 2

    def __init__(self) -> None:
        """Initialize the flow."""
        self._candidates: list[dict[str, Any]] = []

    async def _async_search(self, query: str) -> str | None:
        """Search addresses. Return an error key, or None on success."""
        try:
            addresses, total = await async_search_addresses(
                async_get_clientsession(self.hass), query
            )
        except MinRenovasjonError:
            return "cannot_connect"
        if not addresses:
            return "no_address_found"
        if total > MAX_ADDRESS_HITS:
            return "too_many_addresses"
        self._candidates = addresses
        return None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Search for the address."""
        errors: dict[str, str] = {}
        if user_input is not None:
            if not (error := await self._async_search(user_input[CONF_ADDRESS])):
                return await self.async_step_select_address()
            errors["base"] = error

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_ADDRESS,
                        default=(user_input or {}).get(CONF_ADDRESS, vol.UNDEFINED),
                    ): str
                }
            ),
            errors=errors,
        )

    async def async_step_select_address(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the address from the hits, or search again."""
        errors: dict[str, str] = {}
        if user_input is not None:
            new_search = (user_input.get(CONF_NEW_SEARCH) or "").strip()
            if new_search:
                if error := await self._async_search(new_search):
                    errors["base"] = error
            elif (index := user_input.get(CONF_ADDRESS)) is not None:
                return await self._async_create(self._candidates[int(index)])
            else:
                errors["base"] = "select_or_search"

        options = [
            SelectOptionDict(value=str(i), label=_label(a))
            for i, a in enumerate(self._candidates)
        ]
        return self.async_show_form(
            step_id="select_address",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_ADDRESS): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.LIST
                        )
                    ),
                    vol.Optional(CONF_NEW_SEARCH): str,
                }
            ),
            errors=errors,
        )

    async def _async_create(self, address: dict[str, Any]) -> ConfigFlowResult:
        data = {
            CONF_STREET_NAME: address["adressenavn"],
            CONF_STREET_CODE: str(address["adressekode"]),
            CONF_HOUSE_NUMBER: str(address["nummer"]),
            CONF_MUNICIPALITY_NUMBER: str(address["kommunenummer"]),
            CONF_APP_KEY: DEFAULT_APP_KEY,
        }
        await self.async_set_unique_id(
            f"{data[CONF_MUNICIPALITY_NUMBER]}-{data[CONF_STREET_CODE]}"
            f"-{data[CONF_HOUSE_NUMBER]}"
        )
        self._abort_if_unique_id_configured()

        client = MinRenovasjonClient(
            async_get_clientsession(self.hass),
            municipality_number=data[CONF_MUNICIPALITY_NUMBER],
            street_name=data[CONF_STREET_NAME],
            street_code=data[CONF_STREET_CODE],
            house_number=data[CONF_HOUSE_NUMBER],
            app_key=DEFAULT_APP_KEY,
        )
        try:
            calendar = await client.async_get_calendar()
        except MinRenovasjonError:
            calendar = None
        if not calendar:
            return self.async_show_form(
                step_id="select_address",
                data_schema=vol.Schema({vol.Optional(CONF_NEW_SEARCH): str}),
                errors={"base": "municipality_not_customer"},
            )
        return self.async_create_entry(
            title=f"{data[CONF_STREET_NAME]} {data[CONF_HOUSE_NUMBER]}", data=data
        )
