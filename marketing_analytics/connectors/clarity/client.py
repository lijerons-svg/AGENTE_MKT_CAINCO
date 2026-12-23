"""Microsoft Clarity Data Export API. Límites de Microsoft: solo entrega las
últimas 24, 48 o 72 horas y 10 pedidos por proyecto por día. Por eso el
historial se arma acá, guardando una captura en cada corrida."""
from __future__ import annotations

import requests

from marketing_analytics.connectors.http_utils import TIMEOUT_SEGUNDOS, ApiError

_URL = "https://www.clarity.ms/export-data/api/v1/project-live-insights"


class ClarityClient:
    def obtener(self, token: str, dias: int, por_pagina: bool) -> list[dict]:
        params = {"numOfDays": str(dias)}
        if por_pagina:
            params["dimension1"] = "URL"
        # Sin los reintentos de http_utils: gastarían el cupo de 10 por día.
        respuesta = requests.get(
            _URL, params=params, headers={"Authorization": f"Bearer {token}"}, timeout=TIMEOUT_SEGUNDOS
        )
        if not respuesta.ok:
            raise ApiError(
                f"Error {respuesta.status_code} de Clarity: {respuesta.text[:300]}",
                status_code=respuesta.status_code, payload=respuesta.text,
            )
        datos = respuesta.json()
        return datos if isinstance(datos, list) else []
