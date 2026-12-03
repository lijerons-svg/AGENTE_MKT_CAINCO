import datetime

from marketing_analytics.database.repository import upsert_google_ads_metricas_campanas
from marketing_analytics.models.records import GoogleAdsMetricaCampana


def _metrica(
    fecha=datetime.date(2026, 7, 1), campana_id="111", campana="Campaña A",
    impresiones=1000, clics=50, costo=25.0, customer_id="1234567890",
):
    return GoogleAdsMetricaCampana(
        unidad="Academy Cainco",
        customer_id=customer_id,
        fecha=fecha,
        campana_id=campana_id,
        campana=campana,
        impresiones=impresiones,
        clics=clics,
        costo=costo,
        conversiones=3.5,
    )


def test_metrica_nueva_se_inserta(conn):
    resultado = upsert_google_ads_metricas_campanas(conn, [_metrica()])

    assert resultado.nuevos == 1
    fila = conn.execute(
        "SELECT * FROM google_ads_metricas_campanas WHERE uid = ?",
        ("google_ads|1234567890|2026-07-01|111",),
    ).fetchone()
    assert fila["costo"] == 25.0
    assert fila["unidad"] == "Academy Cainco"


def test_correr_de_nuevo_el_mismo_dia_actualiza_no_duplica(conn):
    upsert_google_ads_metricas_campanas(conn, [_metrica(costo=25.0)])
    resultado = upsert_google_ads_metricas_campanas(conn, [_metrica(costo=40.0)])

    assert resultado.actualizados == 1
    filas = conn.execute("SELECT * FROM google_ads_metricas_campanas").fetchall()
    assert len(filas) == 1
    assert filas[0]["costo"] == 40.0


def test_sin_cambios_se_descarta(conn):
    upsert_google_ads_metricas_campanas(conn, [_metrica()])

    resultado = upsert_google_ads_metricas_campanas(conn, [_metrica()])

    assert resultado.descartados == 1


def test_dos_campanas_el_mismo_dia_no_colisionan(conn):
    upsert_google_ads_metricas_campanas(conn, [_metrica(campana_id="111", costo=25.0)])
    upsert_google_ads_metricas_campanas(conn, [_metrica(campana_id="222", costo=40.0)])

    filas = conn.execute(
        "SELECT campana_id, costo FROM google_ads_metricas_campanas ORDER BY campana_id"
    ).fetchall()
    assert [(f["campana_id"], f["costo"]) for f in filas] == [("111", 25.0), ("222", 40.0)]


def test_dos_cuentas_el_mismo_dia_no_colisionan(conn):
    """El uid es por customer_id+fecha+campana_id, no solo por campana_id —
    dos cuentas (unidades) distintas con una campaña con el mismo ID (poco
    probable pero no imposible) no deben pisarse."""
    upsert_google_ads_metricas_campanas(
        conn, [_metrica(customer_id="111", campana_id="1", costo=10.0)]
    )
    upsert_google_ads_metricas_campanas(
        conn, [_metrica(customer_id="222", campana_id="1", costo=20.0)]
    )

    filas = conn.execute(
        "SELECT customer_id, costo FROM google_ads_metricas_campanas ORDER BY customer_id"
    ).fetchall()
    assert [(f["customer_id"], f["costo"]) for f in filas] == [("111", 10.0), ("222", 20.0)]
