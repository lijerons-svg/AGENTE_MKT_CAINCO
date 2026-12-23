from __future__ import annotations

import datetime
import logging
import sqlite3

from marketing_analytics.config.schema import ClarityConfig
from marketing_analytics.connectors.base import BaseConnector
from marketing_analytics.connectors.clarity.client import ClarityClient
from marketing_analytics.connectors.clarity.mapper import mapear
from marketing_analytics.connectors.http_utils import ApiError
from marketing_analytics.database.repository import ResultadoUpsert, upsert_clarity
from marketing_analytics.models.records import ClarityCaptura

logger = logging.getLogger(__name__)


class ClarityConnector(BaseConnector):
    nombre = "clarity"

    def __init__(self, config: ClarityConfig, tokens: dict[str, str], cliente: ClarityClient | None = None):
        self._config = config
        self._tokens = tokens
        self._client = cliente or ClarityClient()

    def fetch(self, desde: datetime.date, hasta: datetime.date) -> list[ClarityCaptura]:
        # El reporte corre de lunes a viernes: el lunes pide 72 horas para no
        # perder el fin de semana. Varias corridas el mismo día se pisan.
        dias = 3 if hasta.weekday() == 0 else 1
        capturas: list[ClarityCaptura] = []
        fallidos: list[str] = []
        for proyecto in self._config.proyectos:
            token = self._tokens.get(proyecto.token_env, "")
            if not token:
                logger.warning("Clarity '%s': falta %s en el .env, se omite.", proyecto.unidad, proyecto.token_env)
                continue
            try:
                propias: list[ClarityCaptura] = []
                for por_pagina in (False, True):
                    filas = mapear(proyecto.unidad, hasta, dias, self._client.obtener(token, dias, por_pagina))
                    propias += [f for f in filas if bool(f.pagina) == por_pagina]
                capturas += propias
            except ApiError as error:
                if error.status_code == 429:
                    # Cupo diario agotado: ya hay una captura de hoy, no es una falla.
                    logger.warning("Clarity '%s': cupo diario agotado, queda la captura anterior.", proyecto.unidad)
                    continue
                fallidos.append(f"{proyecto.unidad}: {error}")
            except Exception as error:
                fallidos.append(f"{proyecto.unidad}: {error}")
        for fallo in fallidos:
            logger.warning("Clarity falló, se sigue con el resto: %s", fallo)
        if fallidos and not capturas:
            raise RuntimeError(f"Clarity falló: {'; '.join(fallidos)}")
        return capturas

    def upsert(self, conn: sqlite3.Connection, datos: list[ClarityCaptura]) -> ResultadoUpsert:
        return upsert_clarity(conn, datos)
