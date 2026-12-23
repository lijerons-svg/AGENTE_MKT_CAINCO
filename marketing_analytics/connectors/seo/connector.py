"""Conector SEO (Search Console). Guarda totales por día y, por mes, las
búsquedas y páginas principales: por día serían cientos de miles de filas
dentro del HTML, y el filtro del dashboard trabaja por mes."""
from __future__ import annotations

import calendar
import datetime
import logging
import sqlite3
from dataclasses import dataclass, field

from marketing_analytics.config.schema import SeoConfig, SitioSeo
from marketing_analytics.connectors.base import BaseConnector
from marketing_analytics.connectors.http_utils import ruta_de_url
from marketing_analytics.connectors.seo.client import SeoClient
from marketing_analytics.database.repository import (
    ResultadoUpsert, reemplazar_seo_mensual, upsert_seo_diario,
)
from marketing_analytics.models.records import SeoMetricaDiaria, SeoMetricaMensual

logger = logging.getLogger(__name__)

_FILAS_POR_MES = 300


@dataclass
class SeoFetchResult:
    diarias: list[SeoMetricaDiaria] = field(default_factory=list)
    mensuales: list[SeoMetricaMensual] = field(default_factory=list)


def _meses(desde: datetime.date, hasta: datetime.date):
    inicio = desde.replace(day=1)
    while inicio <= hasta:
        fin = inicio.replace(day=calendar.monthrange(inicio.year, inicio.month)[1])
        yield inicio, min(fin, hasta)
        inicio = fin + datetime.timedelta(days=1)


def _agrupar(sitio: SitioSeo, mes: datetime.date, filas: list[dict], con_consulta: bool) -> list[SeoMetricaMensual]:
    """Une variantes de la misma página (?utm…, #ancla) en su ruta. La
    posición se promedia ponderada por impresiones, como hace Google."""
    acumulado: dict[tuple[str, str], list[float]] = {}
    for fila in filas:
        claves = fila["keys"]
        consulta = claves[0] if con_consulta else ""
        clave = (consulta, ruta_de_url(claves[-1]))
        acc = acumulado.setdefault(clave, [0, 0, 0.0])
        acc[0] += int(fila.get("clicks", 0))
        acc[1] += int(fila.get("impressions", 0))
        acc[2] += float(fila.get("position", 0)) * int(fila.get("impressions", 0))
    return [
        SeoMetricaMensual(
            unidad=sitio.unidad, mes=mes, consulta=consulta, pagina=pagina,
            clics=int(clics), impresiones=int(imp), posicion=round(pos / imp, 2) if imp else 0,
        )
        for (consulta, pagina), (clics, imp, pos) in acumulado.items()
    ]


class SeoConnector(BaseConnector):
    nombre = "seo"

    def __init__(self, config: SeoConfig, ruta_credenciales: str, cliente: SeoClient | None = None):
        self._config = config
        self._client = cliente or SeoClient(ruta_credenciales)

    def fetch(self, desde: datetime.date, hasta: datetime.date) -> SeoFetchResult:
        if self._config.historico_desde:
            desde = min(desde, self._config.historico_desde)
        desde = desde.replace(day=1)
        resultado = SeoFetchResult()
        fallidos: list[str] = []

        for sitio in self._config.sitios:
            try:
                parcial = SeoFetchResult()
                for fila in self._client.consultar(
                    sitio.propiedad, sitio.prefijo, desde, hasta, ["date"], 25000
                ):
                    parcial.diarias.append(SeoMetricaDiaria(
                        unidad=sitio.unidad, fecha=datetime.date.fromisoformat(fila["keys"][0]),
                        clics=int(fila.get("clicks", 0)), impresiones=int(fila.get("impressions", 0)),
                        posicion=round(float(fila.get("position", 0)), 2),
                    ))
                for inicio, fin in _meses(desde, hasta):
                    for dimensiones in (["query", "page"], ["page"]):
                        filas = self._client.consultar(
                            sitio.propiedad, sitio.prefijo, inicio, fin, dimensiones, _FILAS_POR_MES
                        )
                        parcial.mensuales += _agrupar(sitio, inicio, filas, len(dimensiones) == 2)
                resultado.diarias += parcial.diarias
                resultado.mensuales += parcial.mensuales
            except Exception as error:
                logger.warning("SEO de '%s' falló, se sigue con el resto: %s", sitio.unidad, error)
                fallidos.append(f"{sitio.unidad}: {error}")

        if fallidos and len(fallidos) == len(self._config.sitios):
            raise RuntimeError(f"Todos los sitios de Search Console fallaron: {'; '.join(fallidos)}")
        return resultado

    def upsert(self, conn: sqlite3.Connection, datos: SeoFetchResult) -> ResultadoUpsert:
        resultado = upsert_seo_diario(conn, datos.diarias)
        resultado += reemplazar_seo_mensual(conn, datos.mensuales)
        return resultado
