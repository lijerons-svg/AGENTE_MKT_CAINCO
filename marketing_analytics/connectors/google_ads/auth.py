"""Cambia el refresh_token (conseguido una sola vez con
obtener_refresh_token.py) por un access_token de corta duración — a
diferencia de GA4 (cuenta de servicio + JWT firmado), Google Ads no tiene
cuenta de servicio: el acceso lo autorizó una persona con permiso en la
cuenta, una sola vez, y esto renueva ese acceso en cada corrida sin volver
a pedir login.
"""
from __future__ import annotations

from marketing_analytics.connectors.http_utils import solicitar

_TOKEN_URL = "https://oauth2.googleapis.com/token"


def obtener_token(client_id: str, client_secret: str, refresh_token: str) -> str:
    datos = solicitar(
        "POST",
        _TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
    )
    return datos["access_token"]
