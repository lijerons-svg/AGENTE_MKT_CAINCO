import datetime
from unittest.mock import MagicMock

import pytest

from marketing_analytics.config.schema import CuentaGoogleAds, GoogleAdsConfig
from marketing_analytics.connectors.google_ads.connector import GoogleAdsConnector


def _cliente_falso(filas_por_campana=None, side_effect=None):
    cliente = MagicMock()
    if side_effect is not None:
        cliente.obtener_metricas_por_campana.side_effect = side_effect
    else:
        cliente.obtener_metricas_por_campana.return_value = filas_por_campana or [
            {
                "fecha": datetime.date(2026, 7, 1), "campana_id": "111", "campana": "Campaña A",
                "impresiones": 1000, "clics": 50, "costo": 25.0, "conversiones": 3.5,
            }
        ]
    return cliente


def test_fetch_recorre_todas_las_cuentas():
    config = GoogleAdsConfig(
        cuentas=[
            CuentaGoogleAds(unidad="Academy Cainco", customer_id="111"),
            CuentaGoogleAds(unidad="Innova Cainco", customer_id="222"),
        ]
    )
    cliente_falso = _cliente_falso()

    conector = GoogleAdsConnector(
        config, "client-id", "client-secret", "refresh-token", "dev-token", cliente=cliente_falso
    )
    resultado = conector.fetch(datetime.date(2026, 7, 1), datetime.date(2026, 7, 1))

    assert len(resultado.metricas_campanas) == 2
    assert {r.unidad for r in resultado.metricas_campanas} == {"Academy Cainco", "Innova Cainco"}
    assert cliente_falso.obtener_metricas_por_campana.call_count == 2


def test_una_cuenta_rota_no_bloquea_a_las_demas():
    config = GoogleAdsConfig(
        cuentas=[
            CuentaGoogleAds(unidad="Academy Cainco", customer_id="111"),
            CuentaGoogleAds(unidad="Cuenta Rota", customer_id="999"),
            CuentaGoogleAds(unidad="Innova Cainco", customer_id="222"),
        ]
    )

    def metricas_con_una_rota(customer_id, desde, hasta):
        if customer_id == "999":
            raise RuntimeError("sin acceso (PERMISSION_DENIED)")
        return [
            {
                "fecha": datetime.date(2026, 7, 1), "campana_id": "111", "campana": "Campaña A",
                "impresiones": 1000, "clics": 50, "costo": 25.0, "conversiones": 3.5,
            }
        ]

    cliente_falso = _cliente_falso(side_effect=metricas_con_una_rota)

    conector = GoogleAdsConnector(
        config, "client-id", "client-secret", "refresh-token", "dev-token", cliente=cliente_falso
    )
    resultado = conector.fetch(datetime.date(2026, 7, 1), datetime.date(2026, 7, 1))

    assert len(resultado.metricas_campanas) == 2
    assert {r.unidad for r in resultado.metricas_campanas} == {"Academy Cainco", "Innova Cainco"}


def test_todas_las_cuentas_fallidas_lanza_error():
    config = GoogleAdsConfig(
        cuentas=[
            CuentaGoogleAds(unidad="Academy Cainco", customer_id="111"),
            CuentaGoogleAds(unidad="Innova Cainco", customer_id="222"),
        ]
    )
    cliente_falso = _cliente_falso(side_effect=RuntimeError("sin acceso"))

    conector = GoogleAdsConnector(
        config, "client-id", "client-secret", "refresh-token", "dev-token", cliente=cliente_falso
    )

    with pytest.raises(RuntimeError, match="Todas las cuentas"):
        conector.fetch(datetime.date(2026, 7, 1), datetime.date(2026, 7, 1))


def test_upsert_delega_al_repositorio(conn):
    config = GoogleAdsConfig(cuentas=[CuentaGoogleAds(unidad="Academy Cainco", customer_id="111")])
    cliente_falso = _cliente_falso()
    conector = GoogleAdsConnector(
        config, "client-id", "client-secret", "refresh-token", "dev-token", cliente=cliente_falso
    )
    datos = conector.fetch(datetime.date(2026, 7, 1), datetime.date(2026, 7, 1))

    resultado = conector.upsert(conn, datos)

    assert resultado.nuevos == 1
    fila = conn.execute("SELECT * FROM google_ads_metricas_campanas").fetchone()
    assert fila["unidad"] == "Academy Cainco"
    assert fila["costo"] == 25.0
