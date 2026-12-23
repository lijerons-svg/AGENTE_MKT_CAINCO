from __future__ import annotations

import datetime

from marketing_analytics.connectors.http_utils import ruta_de_url
from marketing_analytics.models.records import ClarityCaptura

# Señales de frustración: Clarity informa en qué % de sesiones aparecieron.
_SENALES = {
    "deadclickcount": "clics_fallidos",
    "rageclickcount": "clics_rabia",
    "quickbackclick": "retrocesos",
    "excessivescroll": "scroll_excesivo",
    "scripterrorcount": "errores_script",
    "errorclickcount": "clics_error",
}


def _num(fila: dict, *nombres: str) -> float:
    """Clarity mezcla textos y números, y cambia mayúsculas entre campos."""
    for nombre in nombres:
        valor = fila.get(nombre)
        if valor not in (None, ""):
            try:
                return float(valor)
            except (TypeError, ValueError):
                return 0.0
    return 0.0


def mapear(unidad: str, fecha: datetime.date, dias: int, respuesta: list[dict]) -> list[ClarityCaptura]:
    """Una captura por página; si la respuesta no trae URL, la del sitio
    entero (pagina='')."""
    por_pagina: dict[str, dict[str, float]] = {}

    for metrica in respuesta:
        nombre = "".join(str(metrica.get("metricName", "")).lower().split())
        for original in metrica.get("information") or []:
            fila = {str(k).lower(): v for k, v in original.items()}
            pagina = ruta_de_url(str(fila["url"])) if fila.get("url") else ""
            if nombre == "traffic":
                humanas = max(0.0, _num(fila, "totalsessioncount") - _num(fila, "totalbotsessioncount"))
                acc = por_pagina.setdefault(pagina, {})
                acc["sesiones"] = acc.get("sesiones", 0) + humanas
                acc["usuarios"] = acc.get("usuarios", 0) + _num(fila, "distinctusercount", "distantusercount")
                acc["pps"] = acc.get("pps", 0) + humanas * _num(fila, "pagespersessionpercentage")
            elif nombre in _SENALES:
                acc = por_pagina.setdefault(pagina, {})
                campo = _SENALES[nombre]
                con_senal = _num(fila, "sessionscount") * _num(fila, "sessionswithmetricpercentage") / 100
                acc[campo] = acc.get(campo, 0) + con_senal
                if campo == "clics_fallidos":
                    acc["base"] = acc.get("base", 0) + _num(fila, "sessionscount")
            elif nombre in ("scrolldepth", "engagementtime"):
                acc = por_pagina.setdefault(pagina, {})
                for campo, clave in (
                    ("scroll", "averagescrolldepth"), ("tiempo_activo", "activetime"), ("tiempo_total", "totaltime"),
                ):
                    if clave in fila:
                        acc[campo] = acc.get(campo, 0) + _num(fila, clave)
                        acc["n_" + campo] = acc.get("n_" + campo, 0) + 1

    capturas = []
    for pagina, acc in por_pagina.items():
        # sessionsCount es el total sin bots que Clarity usa como base de sus
        # propios porcentajes. "Traffic" no aclara si totalSessionCount ya
        # excluye los bots, así que solo se usa si falta el otro.
        sesiones = acc.get("base") or acc.get("sesiones", 0)
        if not sesiones:
            continue
        promedio = lambda c: acc.get(c, 0) / acc["n_" + c] if acc.get("n_" + c) else 0.0  # noqa: E731
        capturas.append(ClarityCaptura(
            unidad=unidad, fecha=fecha, dias=dias, pagina=pagina, sesiones=round(sesiones),
            usuarios=round(acc.get("usuarios", 0)), paginas_por_sesion=round(acc.get("pps", 0) / acc["sesiones"], 2) if acc.get("sesiones") else 0,
            scroll=round(promedio("scroll"), 2), tiempo_activo=round(promedio("tiempo_activo"), 1),
            tiempo_total=round(promedio("tiempo_total"), 1),
            **{campo: round(acc.get(campo, 0), 1) for campo in _SENALES.values()},
        ))
    return capturas
