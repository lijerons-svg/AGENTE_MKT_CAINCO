import datetime

from marketing_analytics.database.repository import upsert_ga4_metricas_diarias
from marketing_analytics.models.records import GA4MetricaDiaria


def _metrica(fecha=datetime.date(2026, 7, 1), sesiones=100, property_id="123456789"):
    return GA4MetricaDiaria(
        unidad="Academy Cainco",
        property_id=property_id,
        fecha=fecha,
        sesiones=sesiones,
        usuarios_totales=80,
        usuarios_nuevos=20,
    )


def test_metrica_nueva_se_inserta(conn):
    resultado = upsert_ga4_metricas_diarias(conn, [_metrica()])

    assert resultado.nuevos == 1
    fila = conn.execute(
        "SELECT * FROM ga4_metricas_diarias WHERE uid = ?", ("ga4|123456789|2026-07-01",)
    ).fetchone()
    assert fila["sesiones"] == 100
    assert fila["unidad"] == "Academy Cainco"


def test_correr_de_nuevo_el_mismo_dia_actualiza_no_duplica(conn):
    upsert_ga4_metricas_diarias(conn, [_metrica(sesiones=100)])
    resultado = upsert_ga4_metricas_diarias(conn, [_metrica(sesiones=130)])

    assert resultado.actualizados == 1
    filas = conn.execute("SELECT * FROM ga4_metricas_diarias").fetchall()
    assert len(filas) == 1
    assert filas[0]["sesiones"] == 130


def test_sin_cambios_se_descarta(conn):
    upsert_ga4_metricas_diarias(conn, [_metrica()])

    resultado = upsert_ga4_metricas_diarias(conn, [_metrica()])

    assert resultado.descartados == 1


def test_dos_propiedades_el_mismo_dia_no_colisionan(conn):
    """El uid es por property_id+fecha, no solo por fecha — dos propiedades
    (unidades) distintas con datos el mismo día deben guardarse como dos
    filas separadas, no pisarse una a la otra."""
    upsert_ga4_metricas_diarias(conn, [_metrica(property_id="111", sesiones=50)])
    upsert_ga4_metricas_diarias(conn, [_metrica(property_id="222", sesiones=90)])

    filas = conn.execute("SELECT property_id, sesiones FROM ga4_metricas_diarias ORDER BY property_id").fetchall()
    assert [(f["property_id"], f["sesiones"]) for f in filas] == [("111", 50), ("222", 90)]


def _metrica_pagina(fecha=datetime.date(2026, 7, 1), pagina="/curso-emprendimiento", sesiones=5, property_id="476689307"):
    from marketing_analytics.models.records import GA4MetricaPagina

    return GA4MetricaPagina(
        unidad="CAINCO Sitio Principal",
        property_id=property_id,
        fecha=fecha,
        pagina=pagina,
        sesiones=sesiones,
        vistas_pagina=sesiones + 2,
    )


def test_metrica_pagina_nueva_se_inserta(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_paginas

    resultado = upsert_ga4_metricas_paginas(conn, [_metrica_pagina()])

    assert resultado.nuevos == 1
    fila = conn.execute(
        "SELECT * FROM ga4_metricas_paginas WHERE uid = ?",
        ("ga4_pagina|476689307|2026-07-01|/curso-emprendimiento",),
    ).fetchone()
    assert fila["sesiones"] == 5
    assert fila["pagina"] == "/curso-emprendimiento"


def test_dos_paginas_distintas_el_mismo_dia_no_colisionan(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_paginas

    upsert_ga4_metricas_paginas(conn, [_metrica_pagina(pagina="/curso-emprendimiento", sesiones=5)])
    upsert_ga4_metricas_paginas(conn, [_metrica_pagina(pagina="/", sesiones=100)])

    filas = conn.execute("SELECT pagina, sesiones FROM ga4_metricas_paginas ORDER BY pagina").fetchall()
    assert [(f["pagina"], f["sesiones"]) for f in filas] == [("/", 100), ("/curso-emprendimiento", 5)]


def test_correr_de_nuevo_la_misma_pagina_actualiza_no_duplica(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_paginas

    upsert_ga4_metricas_paginas(conn, [_metrica_pagina(sesiones=5)])
    resultado = upsert_ga4_metricas_paginas(conn, [_metrica_pagina(sesiones=9)])

    assert resultado.actualizados == 1
    filas = conn.execute("SELECT * FROM ga4_metricas_paginas").fetchall()
    assert len(filas) == 1
    assert filas[0]["sesiones"] == 9


def _metrica_canal(
    fecha=datetime.date(2026, 7, 1), canal="Organic Social", pagina="/", sesiones=61, property_id="476689307"
):
    from marketing_analytics.models.records import GA4MetricaCanal

    return GA4MetricaCanal(
        unidad="CAINCO Sitio Principal", property_id=property_id, fecha=fecha, canal=canal,
        pagina=pagina, sesiones=sesiones,
    )


def test_metrica_canal_nueva_se_inserta(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_canales

    resultado = upsert_ga4_metricas_canales(conn, [_metrica_canal()])

    assert resultado.nuevos == 1
    fila = conn.execute(
        "SELECT * FROM ga4_metricas_canales WHERE uid = ?",
        ("ga4_canal|476689307|2026-07-01|Organic Social|/",),
    ).fetchone()
    assert fila["sesiones"] == 61


def test_dos_canales_distintos_el_mismo_dia_no_colisionan(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_canales

    upsert_ga4_metricas_canales(conn, [_metrica_canal(canal="Organic Social", sesiones=61)])
    upsert_ga4_metricas_canales(conn, [_metrica_canal(canal="Direct", sesiones=20)])

    filas = conn.execute("SELECT canal, sesiones FROM ga4_metricas_canales ORDER BY canal").fetchall()
    assert [(f["canal"], f["sesiones"]) for f in filas] == [("Direct", 20), ("Organic Social", 61)]


def test_mismo_canal_en_dos_paginas_no_colisiona(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_canales

    upsert_ga4_metricas_canales(conn, [_metrica_canal(pagina="/", sesiones=61)])
    upsert_ga4_metricas_canales(conn, [_metrica_canal(pagina="/curso-x", sesiones=9)])

    filas = conn.execute("SELECT pagina, sesiones FROM ga4_metricas_canales ORDER BY pagina").fetchall()
    assert [(f["pagina"], f["sesiones"]) for f in filas] == [("/", 61), ("/curso-x", 9)]


def _metrica_evento(
    fecha=datetime.date(2026, 7, 1), evento="contact_link_click", pagina="/", conteo=7, property_id="476689307"
):
    from marketing_analytics.models.records import GA4MetricaEvento

    return GA4MetricaEvento(
        unidad="CAINCO Sitio Principal", property_id=property_id, fecha=fecha, evento=evento,
        pagina=pagina, conteo=conteo,
    )


def test_metrica_evento_nueva_se_inserta(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_eventos

    resultado = upsert_ga4_metricas_eventos(conn, [_metrica_evento()])

    assert resultado.nuevos == 1
    fila = conn.execute(
        "SELECT * FROM ga4_metricas_eventos WHERE uid = ?",
        ("ga4_evento|476689307|2026-07-01|contact_link_click|/",),
    ).fetchone()
    assert fila["conteo"] == 7


def test_dos_eventos_distintos_el_mismo_dia_no_colisionan(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_eventos

    upsert_ga4_metricas_eventos(conn, [_metrica_evento(evento="contact_link_click", conteo=7)])
    upsert_ga4_metricas_eventos(conn, [_metrica_evento(evento="btn_consultas", conteo=2)])

    filas = conn.execute("SELECT evento, conteo FROM ga4_metricas_eventos ORDER BY evento").fetchall()
    assert [(f["evento"], f["conteo"]) for f in filas] == [("btn_consultas", 2), ("contact_link_click", 7)]


def _metrica_pais(
    fecha=datetime.date(2026, 7, 1), pais="Bolivia", pagina="/", sesiones=61, property_id="476689307"
):
    from marketing_analytics.models.records import GA4MetricaPais

    return GA4MetricaPais(
        unidad="CAINCO Sitio Principal", property_id=property_id, fecha=fecha, pais=pais,
        pagina=pagina, sesiones=sesiones, usuarios_totales=sesiones - 5,
    )


def test_metrica_pais_nueva_se_inserta(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_paises

    resultado = upsert_ga4_metricas_paises(conn, [_metrica_pais()])

    assert resultado.nuevos == 1
    fila = conn.execute(
        "SELECT * FROM ga4_metricas_paises WHERE uid = ?",
        ("ga4_pais|476689307|2026-07-01|Bolivia|/",),
    ).fetchone()
    assert fila["sesiones"] == 61


def test_dos_paises_distintos_el_mismo_dia_no_colisionan(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_paises

    upsert_ga4_metricas_paises(conn, [_metrica_pais(pais="Bolivia", sesiones=61)])
    upsert_ga4_metricas_paises(conn, [_metrica_pais(pais="United States", sesiones=3)])

    filas = conn.execute("SELECT pais, sesiones FROM ga4_metricas_paises ORDER BY pais").fetchall()
    assert [(f["pais"], f["sesiones"]) for f in filas] == [("Bolivia", 61), ("United States", 3)]


def _metrica_dispositivo(
    fecha=datetime.date(2026, 7, 1), dispositivo="mobile", pagina="/", sesiones=95, property_id="476689307"
):
    from marketing_analytics.models.records import GA4MetricaDispositivo

    return GA4MetricaDispositivo(
        unidad="CAINCO Sitio Principal", property_id=property_id, fecha=fecha, dispositivo=dispositivo,
        pagina=pagina, sesiones=sesiones, usuarios_totales=sesiones - 10,
    )


def test_metrica_dispositivo_nueva_se_inserta(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_dispositivos

    resultado = upsert_ga4_metricas_dispositivos(conn, [_metrica_dispositivo()])

    assert resultado.nuevos == 1
    fila = conn.execute(
        "SELECT * FROM ga4_metricas_dispositivos WHERE uid = ?",
        ("ga4_dispositivo|476689307|2026-07-01|mobile|/",),
    ).fetchone()
    assert fila["sesiones"] == 95


def test_dos_dispositivos_distintos_el_mismo_dia_no_colisionan(conn):
    from marketing_analytics.database.repository import upsert_ga4_metricas_dispositivos

    upsert_ga4_metricas_dispositivos(conn, [_metrica_dispositivo(dispositivo="mobile", sesiones=95)])
    upsert_ga4_metricas_dispositivos(conn, [_metrica_dispositivo(dispositivo="desktop", sesiones=5)])

    filas = conn.execute("SELECT dispositivo, sesiones FROM ga4_metricas_dispositivos ORDER BY dispositivo").fetchall()
    assert [(f["dispositivo"], f["sesiones"]) for f in filas] == [("desktop", 5), ("mobile", 95)]
