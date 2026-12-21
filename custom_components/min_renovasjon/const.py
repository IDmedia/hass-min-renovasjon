"""Constants for the Min Renovasjon integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "min_renovasjon"

CONF_MUNICIPALITY_NUMBER: Final = "municipality_number"
CONF_STREET_NAME: Final = "street_name"
CONF_STREET_CODE: Final = "street_code"
CONF_HOUSE_NUMBER: Final = "house_number"
CONF_APP_KEY: Final = "app_key"

DEFAULT_APP_KEY: Final = "AE13DEEC-804F-4615-A74E-B4FAC11F0A30"
ADDRESS_LOOKUP_URL: Final = "https://ws.geonorge.no/adresser/v1/sok"
PROXY_SERVER_URL: Final = (
    "https://norkartrenovasjon.azurewebsites.net/proxyserver.ashx?server="
)
API_URL: Final = "https://komteksky.norkart.no/MinRenovasjon.Api/api"

UPDATE_INTERVAL: Final = timedelta(hours=1)
