"""Secretos (tokens, API keys) — SIEMPRE desde variables de entorno, nunca
desde config.yaml ni desde el repositorio.

Deliberadamente NO exige acá que estén todos presentes: no todas las
fuentes tienen por qué estar configuradas al mismo tiempo (ej. activar
solo Mailchimp mientras Meta todavía no se configuró). Quién sabe qué
secreto hace falta es `connectors/registry.py`, que ya sabe qué fuentes
están activas en config.yaml.
"""
from __future__ import annotations

import os

from pydantic import BaseModel


class Secrets(BaseModel):
    meta_system_user_token: str = ""
    mailchimp_api_key: str = ""
    sharepoint_tenant_id: str = ""
    sharepoint_client_id: str = ""
    sharepoint_client_secret: str = ""
    linkedin_access_token: str = ""
    # Ruta al archivo .json de la cuenta de servicio de Google (descargado
    # desde Google Cloud Console) — a diferencia de los demás secretos, GA4
    # se autentica con ese archivo entero, no con un token de una sola
    # línea, así que acá se guarda dónde está, nunca su contenido.
    google_service_account_json_path: str = ""
    # Google Ads no tiene cuenta de servicio (ver GoogleAdsConfig): estos 4
    # valores son los que deja el login único hecho con
    # connectors/google_ads/obtener_refresh_token.py.
    google_ads_developer_token: str = ""
    google_ads_client_id: str = ""
    google_ads_client_secret: str = ""
    google_ads_refresh_token: str = ""

    @classmethod
    def from_env(cls) -> "Secrets":
        return cls(
            meta_system_user_token=os.environ.get("META_SYSTEM_USER_TOKEN", ""),
            mailchimp_api_key=os.environ.get("MAILCHIMP_API_KEY", ""),
            sharepoint_tenant_id=os.environ.get("SHAREPOINT_TENANT_ID", ""),
            sharepoint_client_id=os.environ.get("SHAREPOINT_CLIENT_ID", ""),
            sharepoint_client_secret=os.environ.get("SHAREPOINT_CLIENT_SECRET", ""),
            linkedin_access_token=os.environ.get("LINKEDIN_ACCESS_TOKEN", ""),
            google_service_account_json_path=os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON_PATH", ""),
            google_ads_developer_token=os.environ.get("GOOGLE_ADS_DEVELOPER_TOKEN", ""),
            google_ads_client_id=os.environ.get("GOOGLE_ADS_CLIENT_ID", ""),
            google_ads_client_secret=os.environ.get("GOOGLE_ADS_CLIENT_SECRET", ""),
            google_ads_refresh_token=os.environ.get("GOOGLE_ADS_REFRESH_TOKEN", ""),
        )
