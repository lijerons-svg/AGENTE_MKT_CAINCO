import datetime

from marketing_analytics.config.schema import CuentaGoogleAds
from marketing_analytics.connectors.google_ads.mapper import mapear_fila_campana


def test_mapear_fila_campana():
    cuenta = CuentaGoogleAds(unidad="Academy Cainco", customer_id="1234567890")
    fila = {
        "fecha": datetime.date(2026, 7, 15),
        "campana_id": "111",
        "campana": "Campaña A",
        "impresiones": 1000,
        "clics": 50,
        "costo": 25.0,
        "conversiones": 3.5,
    }

    registro = mapear_fila_campana(cuenta, fila)

    assert registro.unidad == "Academy Cainco"
    assert registro.customer_id == "1234567890"
    assert registro.fecha == datetime.date(2026, 7, 15)
    assert registro.campana_id == "111"
    assert registro.campana == "Campaña A"
    assert registro.impresiones == 1000
    assert registro.clics == 50
    assert registro.costo == 25.0
    assert registro.conversiones == 3.5
    assert registro.uid == "google_ads|1234567890|2026-07-15|111"
