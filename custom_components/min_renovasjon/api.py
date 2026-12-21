"""Clients for the Min Renovasjon and Geonorge address APIs."""

from __future__ import annotations

import json
import re
from typing import Any

import aiohttp

from .const import ADDRESS_LOOKUP_URL, API_URL, PROXY_SERVER_URL

TIMEOUT = aiohttp.ClientTimeout(total=30)
MAX_ADDRESS_HITS = 10


class MinRenovasjonError(Exception):
    """The API could not be reached or answered unexpectedly."""


async def _get_json(session: aiohttp.ClientSession, url: str, **kwargs: Any) -> Any:
    try:
        async with session.get(url, timeout=TIMEOUT, **kwargs) as resp:
            text = await resp.text()
            if resp.status != 200:
                raise MinRenovasjonError(f"HTTP {resp.status}: {text[:200]}")
    except (aiohttp.ClientError, TimeoutError) as err:
        raise MinRenovasjonError(f"Error fetching {url}: {err!r}") from err
    try:
        return json.loads(text)
    except ValueError as err:
        raise MinRenovasjonError(f"Invalid JSON from {url}") from err


async def async_search_addresses(
    session: aiohttp.ClientSession, query: str
) -> tuple[list[dict[str, Any]], int]:
    """Search Norwegian addresses. Returns the hits and the total number of hits."""
    # "veg" and "vei" are both used; search for either.
    query = re.sub(r"(.*ve)(i|g)(.*)", r"\1*\3", query)
    data = await _get_json(
        session,
        ADDRESS_LOOKUP_URL,
        params={
            "sok": query,
            "treffPerSide": MAX_ADDRESS_HITS,
            "filtrer": "adresser.kommunenummer,adresser.adressenavn,"
            "adresser.adressekode,adresser.nummer,adresser.kommunenavn,"
            "adresser.postnummer,adresser.poststed",
        },
    )
    addresses = data.get("adresser") or []
    total = data.get("metadata", {}).get("totaltAntallTreff", len(addresses))
    return addresses, total


class MinRenovasjonClient:
    """Client for the waste collection calendar of one address."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        *,
        municipality_number: str,
        street_name: str,
        street_code: str,
        house_number: str,
        app_key: str,
    ) -> None:
        """Initialize the client."""
        self._session = session
        self._query = (
            f"?kommunenr={municipality_number}&gatenavn={street_name}"
            f"&gatekode={street_code}&husnr={house_number}"
        )
        self._headers = {"RenovasjonAppKey": app_key, "Kommunenr": municipality_number}

    async def _get(self, path: str) -> Any:
        # The proxy takes the target URL as it is, without extra encoding.
        return await _get_json(
            self._session, f"{PROXY_SERVER_URL}{API_URL}/{path}", headers=self._headers
        )

    async def async_get_calendar(self) -> list[dict[str, Any]]:
        """Return the collection dates per fraction."""
        return await self._get(f"tommekalender/{self._query}") or []

    async def async_get_fractions(self) -> list[dict[str, Any]]:
        """Return the fractions (waste types) of the municipality."""
        return await self._get("fraksjoner/") or []
