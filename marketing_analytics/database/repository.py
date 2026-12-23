"""Upsert con deduplicación por `uid`. Único punto del sistema que escribe
en la base histórica — los conectores y servicios nunca tocan SQL directo.

Regla: mismo uid + mismos valores => descartado (no-op). Mismo uid + valores
distintos => actualizado (se refrescan las métricas). uid nuevo => nuevo.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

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
    ClarityCaptura,
    SeoMetricaDiaria,
    SeoMetricaMensual,
    LinkedInOrganicoPost,
    MailchimpCampana,
    MailchimpEnlaceWhatsapp,
    MetaAdsRegistro,
    MetaOrganicoPost,
)


@dataclass
class ResultadoUpsert:
    nuevos: int = 0
    actualizados: int = 0
    descartados: int = 0

    def __iadd__(self, other: "ResultadoUpsert") -> "ResultadoUpsert":
        self.nuevos += other.nuevos
        self.actualizados += other.actualizados
        self.descartados += other.descartados
        return self

    @property
    def total(self) -> int:
        return self.nuevos + self.actualizados + self.descartados


def _upsert_por_uid(
    conn: sqlite3.Connection,
    tabla: str,
    uid: str,
    campos: dict,
) -> str:
    fila = conn.execute(f"SELECT * FROM {tabla} WHERE uid = ?", (uid,)).fetchone()

    if fila is None:
        columnas = ["uid", *campos.keys()]
        placeholders = ", ".join(["?"] * len(columnas))
        conn.execute(
            f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES ({placeholders})",
            [uid, *campos.values()],
        )
        return "nuevo"

    hay_cambios = any(fila[campo] != campos[campo] for campo in campos)
    if not hay_cambios:
        return "descartado"

    asignaciones = ", ".join(f"{campo} = ?" for campo in campos)
    conn.execute(
        f"UPDATE {tabla} SET {asignaciones}, actualizado_en = datetime('now') WHERE uid = ?",
        [*campos.values(), uid],
    )
    return "actualizado"


def _registrar(resultado: ResultadoUpsert, tipo: str) -> None:
    if tipo == "nuevo":
        resultado.nuevos += 1
    elif tipo == "actualizado":
        resultado.actualizados += 1
    else:
        resultado.descartados += 1


def upsert_meta_organico(
    conn: sqlite3.Connection, registros: list[MetaOrganicoPost]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "perfil": r.perfil,
            "pagina": r.pagina,
            "red": r.red,
            "fecha_publicacion": r.fecha_publicacion.isoformat(),
            "tipo": r.tipo,
            "descripcion": r.descripcion,
            "alcance": r.alcance,
            "visualizaciones": r.visualizaciones,
            "total_clics": r.total_clics,
            "clics_enlace": r.clics_enlace,
            "reacciones": r.reacciones,
            "comentarios": r.comentarios,
            "compartidos": r.compartidos,
            "total_interacciones": r.total_interacciones,
            "id_publicacion_origen": r.id_publicacion_origen,
            "imagen_url": r.imagen_url,
            "link": r.link,
        }
        tipo = _upsert_por_uid(conn, "meta_organico", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_meta_ads(
    conn: sqlite3.Connection, registros: list[MetaAdsRegistro]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "cuenta_publicitaria": r.cuenta_publicitaria,
            "perfil_unidad": r.perfil_unidad,
            "red": r.red,
            "campana": r.campana,
            "fecha_publicacion": r.fecha_publicacion.isoformat(),
            "objetivo": r.objetivo,
            "moneda": r.moneda,
            "importe_gastado": r.importe_gastado,
            "alcance": r.alcance,
            "impresiones": r.impresiones,
            "clics": r.clics,
            "ctr": r.ctr,
            "cpc": r.cpc,
            "resultados": r.resultados,
            "id_campana_origen": r.id_campana_origen,
            "pagina_origen_id": r.pagina_origen_id,
            "conversaciones_iniciadas": r.conversaciones_iniciadas,
            "fecha_inicio_campana": r.fecha_inicio_campana.isoformat() if r.fecha_inicio_campana else None,
            "fecha_fin_campana": r.fecha_fin_campana.isoformat() if r.fecha_fin_campana else None,
        }
        tipo = _upsert_por_uid(conn, "meta_ads", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_mailchimp_campanas(
    conn: sqlite3.Connection, registros: list[MailchimpCampana]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "id_campana_origen": r.id_campana_origen,
            "nombre_campana": r.nombre_campana,
            "fecha_envio": r.fecha_envio.isoformat(),
            "destinatarios": r.destinatarios,
            "entregas": r.entregas,
            "tasa_apertura": r.tasa_apertura,
            "aperturas_unicas": r.aperturas_unicas,
            "aperturas_totales": r.aperturas_totales,
            "tasa_clics": r.tasa_clics,
            "clics_unicos": r.clics_unicos,
            "clics_totales": r.clics_totales,
            "tasa_rebote": r.tasa_rebote,
            "rebotes": r.rebotes,
            "bajas": r.bajas,
        }
        tipo = _upsert_por_uid(conn, "mailchimp_campanas", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_linkedin_organico(
    conn: sqlite3.Connection, registros: list[LinkedInOrganicoPost]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "pagina": r.pagina,
            "fecha_publicacion": r.fecha_publicacion.isoformat(),
            "tipo": r.tipo,
            "descripcion": r.descripcion,
            "impresiones": r.impresiones,
            "alcance": r.alcance,
            "clics": r.clics,
            "reacciones": r.reacciones,
            "comentarios": r.comentarios,
            "compartidos": r.compartidos,
            "interacciones": r.interacciones,
            "id_publicacion_origen": r.id_publicacion_origen,
        }
        tipo = _upsert_por_uid(conn, "linkedin_organico", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_calendario_publicaciones(
    conn: sqlite3.Connection, registros: list[CalendarioPublicacion]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "id_origen": r.id_origen,
            "fecha_publicacion": r.fecha_publicacion.isoformat() if r.fecha_publicacion else None,
            "perfil": r.perfil,
            "bu": r.bu,
            "campana_evento": r.campana_evento,
            "tipo": r.tipo,
            "canal": r.canal,
            "formato": r.formato,
            "objetivo": r.objetivo,
            "descripcion_copy": r.descripcion_copy,
            "estado": r.estado,
            "responsable": r.responsable,
            "inversion_usd": r.inversion_usd,
            "link_publicacion": r.link_publicacion,
            "vobo_gcri": r.vobo_gcri,
            "notas": r.notas,
        }
        tipo = _upsert_por_uid(conn, "calendario_publicaciones", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_control_perfiles(
    conn: sqlite3.Connection, registros: list[ControlPerfilMensual]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "perfil": r.perfil,
            "red": r.red,
            "anio_mes": r.anio_mes,
            "seguidores": r.seguidores,
            "seguidores_ganados": r.seguidores_ganados,
            "publicaciones_mes": r.publicaciones_mes,
            "likes_mes": r.likes_mes,
            "visualizaciones_mes": r.visualizaciones_mes,
            "comentarios_mes": r.comentarios_mes,
            "compartidos_mes": r.compartidos_mes,
            "interacciones_mes": r.interacciones_mes,
            "tasa_engagement": r.tasa_engagement,
        }
        tipo = _upsert_por_uid(conn, "control_perfiles", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_ga4_metricas_diarias(
    conn: sqlite3.Connection, registros: list[GA4MetricaDiaria]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "unidad": r.unidad,
            "property_id": r.property_id,
            "fecha": r.fecha.isoformat(),
            "sesiones": r.sesiones,
            "usuarios_totales": r.usuarios_totales,
            "usuarios_nuevos": r.usuarios_nuevos,
            "sesiones_interactivas": r.sesiones_interactivas,
            "duracion_interaccion_segundos": r.duracion_interaccion_segundos,
        }
        tipo = _upsert_por_uid(conn, "ga4_metricas_diarias", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_ga4_metricas_paginas(
    conn: sqlite3.Connection, registros: list[GA4MetricaPagina]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "unidad": r.unidad,
            "property_id": r.property_id,
            "fecha": r.fecha.isoformat(),
            "pagina": r.pagina,
            "sesiones": r.sesiones,
            "vistas_pagina": r.vistas_pagina,
            "usuarios_totales": r.usuarios_totales,
            "usuarios_nuevos": r.usuarios_nuevos,
            "sesiones_interactivas": r.sesiones_interactivas,
            "duracion_interaccion_segundos": r.duracion_interaccion_segundos,
        }
        tipo = _upsert_por_uid(conn, "ga4_metricas_paginas", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_ga4_metricas_canales(
    conn: sqlite3.Connection, registros: list[GA4MetricaCanal]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "unidad": r.unidad,
            "property_id": r.property_id,
            "fecha": r.fecha.isoformat(),
            "canal": r.canal,
            "pagina": r.pagina,
            "sesiones": r.sesiones,
        }
        tipo = _upsert_por_uid(conn, "ga4_metricas_canales", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_ga4_metricas_eventos(
    conn: sqlite3.Connection, registros: list[GA4MetricaEvento]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "unidad": r.unidad,
            "property_id": r.property_id,
            "fecha": r.fecha.isoformat(),
            "evento": r.evento,
            "pagina": r.pagina,
            "conteo": r.conteo,
        }
        tipo = _upsert_por_uid(conn, "ga4_metricas_eventos", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_ga4_metricas_paises(
    conn: sqlite3.Connection, registros: list[GA4MetricaPais]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "unidad": r.unidad,
            "property_id": r.property_id,
            "fecha": r.fecha.isoformat(),
            "pais": r.pais,
            "pagina": r.pagina,
            "sesiones": r.sesiones,
            "usuarios_totales": r.usuarios_totales,
        }
        tipo = _upsert_por_uid(conn, "ga4_metricas_paises", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_ga4_metricas_dispositivos(
    conn: sqlite3.Connection, registros: list[GA4MetricaDispositivo]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "unidad": r.unidad,
            "property_id": r.property_id,
            "fecha": r.fecha.isoformat(),
            "dispositivo": r.dispositivo,
            "pagina": r.pagina,
            "sesiones": r.sesiones,
            "usuarios_totales": r.usuarios_totales,
        }
        tipo = _upsert_por_uid(conn, "ga4_metricas_dispositivos", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_google_ads_metricas_campanas(
    conn: sqlite3.Connection, registros: list[GoogleAdsMetricaCampana]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        campos = {
            "unidad": r.unidad,
            "customer_id": r.customer_id,
            "fecha": r.fecha.isoformat(),
            "campana_id": r.campana_id,
            "campana": r.campana,
            "impresiones": r.impresiones,
            "clics": r.clics,
            "costo": r.costo,
            "conversiones": r.conversiones,
        }
        tipo = _upsert_por_uid(conn, "google_ads_metricas_campanas", r.uid, campos)
        _registrar(resultado, tipo)
    conn.commit()
    return resultado


def upsert_mailchimp_enlaces_whatsapp(
    conn: sqlite3.Connection, registros: list[MailchimpEnlaceWhatsapp]
) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        fila = conn.execute(
            "SELECT clics FROM mailchimp_enlaces_whatsapp WHERE id_campana_origen = ? AND url = ?",
            (r.id_campana_origen, r.url),
        ).fetchone()
        if fila is None:
            conn.execute(
                "INSERT INTO mailchimp_enlaces_whatsapp (id_campana_origen, url, clics) "
                "VALUES (?, ?, ?)",
                (r.id_campana_origen, r.url, r.clics),
            )
            resultado.nuevos += 1
        elif fila["clics"] != r.clics:
            conn.execute(
                "UPDATE mailchimp_enlaces_whatsapp SET clics = ? "
                "WHERE id_campana_origen = ? AND url = ?",
                (r.clics, r.id_campana_origen, r.url),
            )
            resultado.actualizados += 1
        else:
            resultado.descartados += 1
    conn.commit()
    return resultado


def upsert_seo_diario(conn: sqlite3.Connection, registros: list[SeoMetricaDiaria]) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        _registrar(resultado, _upsert_por_uid(conn, "seo_metricas_diarias", r.uid, r.model_dump(mode="json")))
    conn.commit()
    return resultado


def reemplazar_seo_mensual(conn: sqlite3.Connection, registros: list[SeoMetricaMensual]) -> ResultadoUpsert:
    """Reemplaza cada sitio+mes completo: es un ranking, y una fila que salió
    del ranking tiene que irse en vez de quedar con valores viejos."""
    resultado = ResultadoUpsert()
    for unidad, mes in sorted({(r.unidad, r.mes.isoformat()) for r in registros}):
        conn.execute("DELETE FROM seo_metricas_mensuales WHERE unidad = ? AND mes = ?", (unidad, mes))
    conn.executemany(
        "INSERT INTO seo_metricas_mensuales (unidad, mes, consulta, pagina, clics, impresiones, posicion) "
        "VALUES (:unidad, :mes, :consulta, :pagina, :clics, :impresiones, :posicion)",
        [r.model_dump(mode="json") for r in registros],
    )
    conn.commit()
    resultado.actualizados += len(registros)
    return resultado


def upsert_clarity(conn: sqlite3.Connection, registros: list[ClarityCaptura]) -> ResultadoUpsert:
    resultado = ResultadoUpsert()
    for r in registros:
        _registrar(resultado, _upsert_por_uid(conn, "clarity_capturas", r.uid, r.model_dump(mode="json")))
    conn.commit()
    return resultado
