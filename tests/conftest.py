"""Fixtures for the Min Renovasjon tests."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import AsyncMock, patch

import pytest

CALENDAR = [
    {"FraksjonId": 1, "Tommedatoer": ["2026-12-20T00:00:00", "2026-12-23T00:00:00"]},
    {"FraksjonId": 2, "Tommedatoer": ["2027-01-04T00:00:00"]},
]
FRACTIONS = [
    {"Id": 1, "Navn": "Restavfall", "NorkartStandardFraksjonIkon": "rest.png"},
    {"Id": 2, "Navn": "Papir", "NorkartStandardFraksjonIkon": "papir.png"},
    {"Id": 3, "Navn": "Glass", "NorkartStandardFraksjonIkon": "glass.png"},
]
ADDRESS = {
    "adressenavn": "Storgata",
    "nummer": 1,
    "adressekode": 1234,
    "kommunenummer": "0301",
    "postnummer": "0155",
    "poststed": "OSLO",
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in all tests."""
    return


@pytest.fixture
def api() -> Generator[dict[str, AsyncMock]]:
    """Patch the APIs."""
    with (
        patch(
            "custom_components.min_renovasjon.api.MinRenovasjonClient.async_get_calendar",
            AsyncMock(return_value=CALENDAR),
        ) as calendar,
        patch(
            "custom_components.min_renovasjon.api.MinRenovasjonClient.async_get_fractions",
            AsyncMock(return_value=FRACTIONS),
        ),
        patch(
            "custom_components.min_renovasjon.config_flow.async_search_addresses",
            AsyncMock(return_value=([ADDRESS], 1)),
        ) as search,
    ):
        yield {"calendar": calendar, "search": search}
