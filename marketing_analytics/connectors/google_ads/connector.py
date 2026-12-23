"""Conector Google Ads: recorre TODAS las cuentas de config.yaml (una por
unidad, ver GoogleAdsConfig) sin ningún cambio de código al agregar una
nueva.

Mismo criterio de tolerancia a fallos que GA4/Meta Orgánico: una cuenta mal
configurada o sin acceso concedido no debe tumbar a las demás — se procesan
todas, se loguea claro cuál falló y por qué, y se guarda igual lo que sí
funcionó. Solo si TODAS fallan se considera la corrida del conector como
fallida.
"""
from __future__ import annotations

import datetime
import logging
import sqlite3
from dataclasses import dataclass, field

from marketing_analytics.config.schema import GoogleAdsConfig
from marketing_analytics.connectors.base import BaseConnector
from marketing_analytics.connectors.google_ads.client import GoogleAdsClient
from marketing_analytics.connectors.google_ads.mapper import mapear_fila_campana
from marketing_analytics.database.repository import (
    ResultadoUpsert,
    upsert_google_ads_metricas_campanas,
)
from marketing_analytics.models.records import GoogleAdsMetricaCampana

logger = logging.getLogger(__name__)


@dataclass
class GoogleAdsFetchResult:
    metricas_campanas: list[GoogleAdsMetricaCampana] = field(default_factory=list)


class GoogleAdsConnector(BaseConnector):
    nombre = "google_ads"

    def __init__(
        self,
        config: GoogleAdsConfig,
        client_id: str,
        client_secret: str,
        refresh_token: str,
        developer_token: str,
        cliente: GoogleAdsClient | None = None,
    ):
        self._config = config
        self._client = cliente or GoogleAdsClient(
            client_id,
            client_secret,
            refresh_token,
            developer_token,
            login_customer_id=config.login_customer_id,
        )

    def fetch(self, desde: datetime.date, hasta: datetime.date) -> GoogleAdsFetchResult:
        resultado = GoogleAdsFetchResult()
        fallidas: list[str] = []
        if self._config.historico_desde:
            desde = min(desde, self._config.historico_desde)

        for cuenta in self._config.cuentas:
            try:
                filas = self._client.obtener_metricas_por_campana(
                    cuenta.customer_id, desde, hasta
                )
                resultado.metricas_campanas.extend(
                    mapear_fila_campana(cuenta, fila) for fila in filas
                )
            except Exception as error:
                logger.warning(
                    "Cuenta de Google Ads '%s' (%s) falló, se sigue con el resto: %s",
                    cuenta.unidad, cuenta.customer_id, error,
                )
                fallidas.append(f"{cuenta.unidad} ({cuenta.customer_id}): {error}")

        if fallidas:
            resumen = "; ".join(fallidas)
            if len(fallidas) == len(self._config.cuentas):
                raise RuntimeError(f"Todas las cuentas de Google Ads fallaron: {resumen}")
            logger.warning(
                "%d de %d cuentas de Google Ads fallaron (se guardó el resto): %s",
                len(fallidas), len(self._config.cuentas), resumen,
            )

        return resultado

    def upsert(self, conn: sqlite3.Connection, datos: GoogleAdsFetchResult) -> ResultadoUpsert:
        return upsert_google_ads_metricas_campanas(conn, datos.metricas_campanas)
