"""Cliente delgado sobre la Google Ads API (REST + GAQL), vía REST directo
(sin la librería oficial de Google, pesada) — mismo patrón liviano que los
demás conectores.

Trae, por cuenta: el desglose diario por campaña (impresiones, clics,
costo, conversiones).

Versión de la API: Google Ads saca una versión mayor nueva cada varios
meses y cada una queda vigente ~1 año desde su lanzamiento — revisar
developers.google.com/google-ads/api/docs/release-notes antes de asumir
que _API_VERSION acá abajo sigue vigente.
"""
from __future__ import annotations

import datetime
from typing import Callable

from marketing_analytics.connectors.google_ads.auth import obtener_token
from marketing_analytics.connectors.http_utils import solicitar

_API_VERSION = "v26"
_BASE_URL = f"https://googleads.googleapis.com/{_API_VERSION}"


def _limpiar_customer_id(customer_id: str) -> str:
    """Google muestra el ID con guiones ("123-456-7890") pero la API lo
    pide sin ellos."""
    return customer_id.replace("-", "").strip()


class GoogleAdsClient:
    def __init__(
        self,
        client_id: str,
        client_secret: str,
        refresh_token: str,
        developer_token: str = "",
        login_customer_id: str = "",
        obtener_token_fn: Callable[[str, str, str], str] = obtener_token,
    ):
        self._client_id = client_id
        self._client_secret = client_secret
        self._refresh_token = refresh_token
        self._developer_token = developer_token
        self._login_customer_id = (
            _limpiar_customer_id(login_customer_id) if login_customer_id else ""
        )
        # Inyectable para tests: evita depender de un refresh_token real (y
        # de hacer la llamada de red a Google para cambiarlo por un access
        # token) solo para probar la forma de la consulta y el mapeo de la
        # respuesta.
        self._obtener_token_fn = obtener_token_fn

    def _headers(self) -> dict:
        token = self._obtener_token_fn(self._client_id, self._client_secret, self._refresh_token)
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        # Opcional: Google retiró los developer tokens en septiembre de 2026;
        # el permiso ahora lo da el proyecto de Google Cloud del OAuth client.
        if self._developer_token:
            headers["developer-token"] = self._developer_token
        if self._login_customer_id:
            headers["login-customer-id"] = self._login_customer_id
        return headers

    def obtener_metricas_por_campana(
        self, customer_id: str, desde: datetime.date, hasta: datetime.date
    ) -> list[dict]:
        """Devuelve una fila por día+campaña (impresiones, clics, costo,
        conversiones), para el rango [desde, hasta] (inclusive)."""
        customer_id = _limpiar_customer_id(customer_id)
        query = (
            "SELECT campaign.id, campaign.name, segments.date, "
            "metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions "
            "FROM campaign "
            f"WHERE segments.date BETWEEN '{desde.isoformat()}' AND '{hasta.isoformat()}' "
            "ORDER BY segments.date"
        )

        filas: list[dict] = []
        page_token: str | None = None
        while True:
            # Sin pageSize: la API usa páginas fijas y rechaza el parámetro.
            body: dict = {"query": query}
            if page_token:
                body["pageToken"] = page_token

            data = solicitar(
                "POST",
                f"{_BASE_URL}/customers/{customer_id}/googleAds:search",
                headers=self._headers(),
                json=body,
            )

            for fila in data.get("results", []):
                campana = fila["campaign"]
                metricas = fila.get("metrics", {})
                filas.append(
                    {
                        "fecha": datetime.date.fromisoformat(fila["segments"]["date"]),
                        "campana_id": str(campana["id"]),
                        "campana": campana.get("name", ""),
                        "impresiones": int(metricas.get("impressions", 0)),
                        "clics": int(metricas.get("clicks", 0)),
                        "costo": int(metricas.get("costMicros", 0)) / 1_000_000,
                        "conversiones": float(metricas.get("conversions", 0)),
                    }
                )

            page_token = data.get("nextPageToken")
            if not page_token:
                break

        return filas
