import datetime

from marketing_analytics.config.schema import AppConfig
from marketing_analytics.dashboard.control_contenido.data_builder import (
    construir_datos_control_contenido,
)
from marketing_analytics.database.repository import (
    upsert_calendario_publicaciones,
    upsert_control_perfiles,
    upsert_ga4_metricas_canales,
    upsert_ga4_metricas_diarias,
    upsert_ga4_metricas_dispositivos,
    upsert_ga4_metricas_eventos,
    upsert_ga4_metricas_paginas,
    upsert_ga4_metricas_paises,
    upsert_google_ads_metricas_campanas,
    upsert_mailchimp_campanas,
    upsert_mailchimp_enlaces_whatsapp,
    upsert_meta_ads,
    upsert_meta_organico,
)
from marketing_analytics.models.records import (
    CalendarioPublicacion,
    ControlPerfilMensual,
    GA4MetricaCanal,
    GA4MetricaDiaria,
    GA4MetricaDispositivo,
    GA4MetricaEvento,
    GA4MetricaPagina,
    GA4MetricaPais,
    GoogleAdsMetricaCampana,
    MailchimpCampana,
    MailchimpEnlaceWhatsapp,
    MetaAdsRegistro,
    MetaOrganicoPost,
)

_CONFIG = AppConfig.model_validate(
    {
        "mailchimp": {"server_prefix": "us21", "enabled": False},
        "meta": {
            "organico": {
                "perfiles": [
                    {
                        "id": "p1",
                        "nombre": "Academy Cainco",
                        "unidad": "Academy Cainco",
                        "alias_pauta": "ACADEMY",
                        "red": "facebook",
                        "page_id": "1",
                    },
                    {
                        "id": "p2",
                        "nombre": "CAINCO",
                        "unidad": "CAINCO",
                        "alias_pauta": "CAINCO",
                        "red": "facebook",
                        "page_id": "2",
                    },
                    {
                        "id": "p3",
                        "nombre": "Cainco Bolivia (IG)",
                        "unidad": "Cainco Bolivia",
                        "red": "instagram",
                        "ig_user_id": "3",
                    },
                ]
            }
        },
    }
)


def test_perfiles_quedan_agrupados_por_unidad(conn):
    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert set(datos["unidades"].keys()) == {"Academy Cainco", "CAINCO", "Cainco Bolivia"}
    assert datos["unidades"]["Academy Cainco"]["perfiles"] == [
        {"nombre": "Academy Cainco", "red": "facebook"}
    ]


def test_meta_organico_va_a_la_unidad_de_su_perfil(conn):
    upsert_meta_organico(
        conn,
        [
            MetaOrganicoPost(
                perfil="Academy Cainco",
                pagina="Academy Cainco",
                red="facebook",
                fecha_publicacion=datetime.date(2026, 7, 1),
                tipo="imagen",
                id_publicacion_origen="post_1",
            )
        ],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert len(datos["unidades"]["Academy Cainco"]["meta_organico"]) == 1
    assert datos["unidades"]["CAINCO"]["meta_organico"] == []


def test_meta_ads_matchea_por_alias_de_la_campana(conn):
    upsert_meta_ads(
        conn,
        [
            MetaAdsRegistro(
                cuenta_publicitaria="act_1",
                perfil_unidad="Cuenta X",
                red="facebook",
                campana="ENERO 2026 - ACADEMY - CURSO",
                fecha_publicacion=datetime.date(2026, 1, 1),
                objetivo="TRAFFIC",
                moneda="BOB",
                id_campana_origen="camp_1",
            ),
            MetaAdsRegistro(
                cuenta_publicitaria="act_1",
                perfil_unidad="Cuenta X",
                red="facebook",
                campana="CAMPAÑA SIN MARCA RECONOCIBLE",
                fecha_publicacion=datetime.date(2026, 1, 2),
                objetivo="TRAFFIC",
                moneda="BOB",
                id_campana_origen="camp_2",
            ),
        ],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert len(datos["unidades"]["Academy Cainco"]["meta_ads"]) == 1
    assert datos["unidades"]["Academy Cainco"]["meta_ads"][0]["campana"] == "ENERO 2026 - ACADEMY - CURSO"
    # la campaña sin marca reconocible no se le asigna a ninguna unidad
    assert all(
        "SIN MARCA" not in c["campana"]
        for u in datos["unidades"].values()
        for c in u["meta_ads"]
    )


def test_meta_ads_sin_alias_matchea_por_pagina_origen_del_boost(conn):
    """Una campaña de "Promocionar" (boost de un post) le pone a la campaña
    un nombre automático que no menciona ninguna unidad — se ubica por la
    página de origen del post en vez de perderse."""
    upsert_meta_ads(
        conn,
        [
            MetaAdsRegistro(
                cuenta_publicitaria="act_1",
                perfil_unidad="Cuenta X",
                red="facebook",
                campana="Boosted post: Hoy da inicio la Rueda de Negocios",
                fecha_publicacion=datetime.date(2026, 9, 1),
                objetivo="TRAFFIC",
                moneda="BOB",
                id_campana_origen="camp_boost",
                pagina_origen_id="2",
            ),
        ],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert len(datos["unidades"]["CAINCO"]["meta_ads"]) == 1
    assert datos["unidades"]["Academy Cainco"]["meta_ads"] == []


def test_meta_ads_sin_alias_ni_pagina_conocida_sigue_sin_asignarse(conn):
    upsert_meta_ads(
        conn,
        [
            MetaAdsRegistro(
                cuenta_publicitaria="act_1",
                perfil_unidad="Cuenta X",
                red="facebook",
                campana="Boosted post: algo genérico",
                fecha_publicacion=datetime.date(2026, 9, 1),
                objetivo="TRAFFIC",
                moneda="BOB",
                id_campana_origen="camp_boost_2",
                pagina_origen_id="999999",
            ),
        ],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert all(u["meta_ads"] == [] for u in datos["unidades"].values())


def test_calendario_matchea_por_bu(conn):
    upsert_calendario_publicaciones(
        conn,
        [
            CalendarioPublicacion(
                id_origen="1",
                fecha_publicacion=datetime.date(2026, 1, 1),
                perfil="CAINCO",
                bu="Academy",
                campana_evento="ENERO 2026 - ACADEMY - CURSO",
                estado="Publicado",
            )
        ],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert len(datos["unidades"]["Academy Cainco"]["calendario"]) == 1


def test_control_perfiles_suma_facebook_e_instagram_de_la_misma_unidad(conn):
    upsert_control_perfiles(
        conn,
        [
            ControlPerfilMensual(
                perfil="CAINCO", red="facebook", anio_mes="2026-07", seguidores=1000,
                seguidores_ganados=10, publicaciones_mes=5, likes_mes=50,
                visualizaciones_mes=500, comentarios_mes=20, compartidos_mes=5,
                interacciones_mes=75,
            ),
        ],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)
    filas = datos["unidades"]["CAINCO"]["control_perfiles"]

    assert len(filas) == 1
    assert filas[0]["seguidores"] == 1000
    assert filas[0]["tasa_engagement"] == 0.075


def test_control_perfiles_red_conserva_el_desglose_sin_sumar(conn):
    """Las donas Facebook vs. Instagram del dashboard necesitan el dato
    por red, sin sumar entre perfiles de la misma unidad."""
    upsert_control_perfiles(
        conn,
        [
            ControlPerfilMensual(
                perfil="CAINCO", red="facebook", anio_mes="2026-07", seguidores=1000,
                seguidores_ganados=10, publicaciones_mes=5, likes_mes=50,
                visualizaciones_mes=500, comentarios_mes=20, compartidos_mes=5,
                interacciones_mes=75,
            ),
        ],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)
    filas_red = datos["unidades"]["CAINCO"]["control_perfiles_red"]

    assert len(filas_red) == 1
    assert filas_red[0]["red"] == "facebook"
    assert filas_red[0]["seguidores"] == 1000
    assert filas_red[0]["tasa_engagement"] == 0.075


def test_mailchimp_es_global_e_incluye_clics_whatsapp(conn):
    """Mailchimp no se liga a ninguna unidad (decisión de la usuaria): va
    aparte, a nivel raíz, con los clics a wa.me ya sumados por campaña."""
    upsert_mailchimp_campanas(
        conn,
        [
            MailchimpCampana(
                id_campana_origen="camp_1", nombre_campana="Newsletter Julio",
                fecha_envio=datetime.date(2026, 7, 1), destinatarios=1000, entregas=980,
                tasa_apertura=0.3, aperturas_unicas=294, aperturas_totales=350,
                tasa_clics=0.05, clics_unicos=49, clics_totales=60, bajas=3,
            ),
        ],
    )
    upsert_mailchimp_enlaces_whatsapp(
        conn,
        [MailchimpEnlaceWhatsapp(id_campana_origen="camp_1", url="https://wa.me/123", clics=12)],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert len(datos["mailchimp"]) == 1
    assert datos["mailchimp"][0]["nombre_campana"] == "Newsletter Julio"
    assert datos["mailchimp"][0]["clics_whatsapp"] == 12


def test_ga4_queda_global_con_sus_cuatro_desgloses(conn):
    """GA4 también queda a nivel raíz (no anidado en `unidades`): sus
    "unidad" son sitios web, un set completamente distinto al de los
    perfiles de Facebook/Instagram."""
    upsert_ga4_metricas_diarias(
        conn,
        [GA4MetricaDiaria(
            unidad="CAINCO Sitio Principal", property_id="476689307",
            fecha=datetime.date(2026, 7, 1), sesiones=100, usuarios_totales=80, usuarios_nuevos=20,
        )],
    )
    upsert_ga4_metricas_paginas(
        conn,
        [GA4MetricaPagina(
            unidad="CAINCO Sitio Principal", property_id="476689307",
            fecha=datetime.date(2026, 7, 1), pagina="/curso-emprendimiento", sesiones=10, vistas_pagina=15,
        )],
    )
    upsert_ga4_metricas_canales(
        conn,
        [GA4MetricaCanal(
            unidad="CAINCO Sitio Principal", property_id="476689307",
            fecha=datetime.date(2026, 7, 1), canal="Organic Social", pagina="/curso-emprendimiento", sesiones=40,
        )],
    )
    upsert_ga4_metricas_eventos(
        conn,
        [GA4MetricaEvento(
            unidad="CAINCO Sitio Principal", property_id="476689307",
            fecha=datetime.date(2026, 7, 1), evento="contact_link_click", pagina="/curso-emprendimiento", conteo=3,
        )],
    )
    upsert_ga4_metricas_paises(
        conn,
        [GA4MetricaPais(
            unidad="CAINCO Sitio Principal", property_id="476689307",
            fecha=datetime.date(2026, 7, 1), pais="Bolivia", pagina="/curso-emprendimiento",
            sesiones=38, usuarios_totales=30,
        )],
    )
    upsert_ga4_metricas_dispositivos(
        conn,
        [GA4MetricaDispositivo(
            unidad="CAINCO Sitio Principal", property_id="476689307",
            fecha=datetime.date(2026, 7, 1), dispositivo="mobile", pagina="/curso-emprendimiento",
            sesiones=38, usuarios_totales=30,
        )],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert len(datos["ga4"]["diarias"]) == 1
    assert datos["ga4"]["diarias"][0]["sesiones"] == 100
    assert datos["ga4"]["diarias"][0]["sesiones_interactivas"] == 0
    assert datos["ga4"]["diarias"][0]["duracion_interaccion_segundos"] == 0
    assert len(datos["ga4"]["paginas"]) == 1
    assert datos["ga4"]["paginas"][0]["pagina"] == "/curso-emprendimiento"
    assert len(datos["ga4"]["canales"]) == 1
    assert datos["ga4"]["canales"][0]["canal"] == "Organic Social"
    assert len(datos["ga4"]["eventos"]) == 1
    assert datos["ga4"]["eventos"][0]["evento"] == "contact_link_click"
    assert len(datos["ga4"]["paises"]) == 1
    assert datos["ga4"]["paises"][0]["pais"] == "Bolivia"
    assert len(datos["ga4"]["dispositivos"]) == 1
    assert datos["ga4"]["dispositivos"][0]["dispositivo"] == "mobile"


def test_google_ads_queda_global(conn):
    """Google Ads también queda a nivel raíz (no anidado en `unidades`):
    sus "unidad" son cuentas de pauta paga de Google, un set propio que no
    tiene por qué coincidir con las unidades de Meta/GA4."""
    upsert_google_ads_metricas_campanas(
        conn,
        [GoogleAdsMetricaCampana(
            unidad="Academy Cainco", customer_id="1234567890",
            fecha=datetime.date(2026, 7, 1), campana_id="111", campana="Campaña A",
            impresiones=1000, clics=50, costo=25.0, conversiones=3.5,
        )],
    )

    datos = construir_datos_control_contenido(conn, _CONFIG)

    assert len(datos["google_ads"]["campanas"]) == 1
    assert datos["google_ads"]["campanas"][0]["campana"] == "Campaña A"
    assert datos["google_ads"]["campanas"][0]["costo"] == 25.0
