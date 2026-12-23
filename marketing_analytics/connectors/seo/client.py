"""Google Search Console (Search Analytics API) por REST directo.

Usa la MISMA cuenta de servicio que GA4: solo hay que agregar su correo
como usuario "Restringido" en la propiedad de Search Console y habilitar
la "Google Search Console API" en su proyecto de Google Cloud.
"""
from __future__ import annotations

import datetime
from typing import Callable
from urllib.parse import quote

from marketing_analytics.connectors.ga4.auth import obtener_token
from marketing_analytics.connectors.http_utils import solicitar

SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
_BASE = "https://www.googleapis.com/webmasters/v3/sites"


class SeoClient:
    def __init__(self, ruta_credenciales: str, obtener_token_fn: Callable[[], str] | None = None):
        self._obtener_token = obtener_token_fn or (lambda: obtener_token(ruta_credenciales, SCOPE))
        self._token: str | None = None

    def consultar(
        self, propiedad: str, prefijo: str, desde: datetime.date, hasta: datetime.date,
        dimensiones: list[str], limite: int,
    ) -> list[dict]:
        """Filas {keys, clicks, impressions, position}, de más a menos clics."""
        if self._token is None:
            self._token = self._obtener_token()
        cuerpo: dict = {
            "startDate": desde.isoformat(),
            "endDate": hasta.isoformat(),
            "dimensions": dimensiones,
            "rowLimit": limite,
            "dataState": "all",
        }
        if prefijo:
            # Una propiedad de dominio trae todos los subdominios juntos.
            cuerpo["dimensionFilterGroups"] = [{"filters": [
                {"dimension": "page", "operator": "contains", "expression": prefijo},
            ]}]
        datos = solicitar(
            "POST", f"{_BASE}/{quote(propiedad, safe='')}/searchAnalytics/query",
            headers={"Authorization": f"Bearer {self._token}"}, json=cuerpo,
        )
        return datos.get("rows", [])
