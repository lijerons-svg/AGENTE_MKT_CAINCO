"""Secretos (tokens, API keys) — SIEMPRE desde variables de entorno, nunca
desde config.yaml ni desde el repositorio.

Deliberadamente NO exige acá que estén todos presentes: no todas las
fuentes tienen por qué estar configuradas al mismo tiempo (ej. activar
solo Mailchimp mientras Meta todavía no se configuró). Quién sabe qué
secreto hace falta es `connectors/registry.py`, que ya sabe qué fuentes
están activas en config.yaml.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from pydantic import BaseModel, Field


def _autorizacion_google_ads() -> dict:
    """Autorización ya guardada en esta PC por el conector de Google Ads de
    Claude Desktop. Se usa solo si el .env no trae las credenciales: así hay
    un único lugar donde autorizar, y el secreto no se copia a otro archivo."""
    ruta = os.environ.get("GOOGLE_ADS_AUTORIZACION_JSON_PATH", "")
    if not ruta and os.environ.get("LOCALAPPDATA"):
        ruta = str(Path(os.environ["LOCALAPPDATA"]) / "google-ads-mcp" / "autorizacion.json")
    if not ruta:
        return {}
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return datos if isinstance(datos, dict) else {}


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
    # Google Ads no tiene cuenta de servicio (ver GoogleAdsConfig): estos
    # valores salen del .env (connectors/google_ads/obtener_refresh_token.py)
    # o, si faltan ahí, de la autorización del conector de Claude Desktop.
    # El developer token es opcional desde septiembre de 2026.
    google_ads_developer_token: str = ""
    google_ads_client_id: str = ""
    google_ads_client_secret: str = ""
    google_ads_refresh_token: str = ""
    # Un token por proyecto de Clarity: todas las variables CLARITY_TOKEN_*.
    clarity_tokens: dict[str, str] = Field(default_factory=dict)

    @classmethod
    def from_env(cls) -> "Secrets":
        ads = {
            "client_id": os.environ.get("GOOGLE_ADS_CLIENT_ID", ""),
            "client_secret": os.environ.get("GOOGLE_ADS_CLIENT_SECRET", ""),
            "refresh_token": os.environ.get("GOOGLE_ADS_REFRESH_TOKEN", ""),
        }
        if not all(ads.values()):
            # Las tres van juntas: un refresh_token solo sirve con el OAuth
            # client que lo generó, así que nunca se mezclan los dos orígenes.
            guardada = _autorizacion_google_ads()
            if all(guardada.get(clave) for clave in ads):
                ads = {clave: guardada[clave] for clave in ads}
        return cls(
            meta_system_user_token=os.environ.get("META_SYSTEM_USER_TOKEN", ""),
            mailchimp_api_key=os.environ.get("MAILCHIMP_API_KEY", ""),
            sharepoint_tenant_id=os.environ.get("SHAREPOINT_TENANT_ID", ""),
            sharepoint_client_id=os.environ.get("SHAREPOINT_CLIENT_ID", ""),
            sharepoint_client_secret=os.environ.get("SHAREPOINT_CLIENT_SECRET", ""),
            linkedin_access_token=os.environ.get("LINKEDIN_ACCESS_TOKEN", ""),
            google_service_account_json_path=os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON_PATH", ""),
            google_ads_developer_token=os.environ.get("GOOGLE_ADS_DEVELOPER_TOKEN", ""),
            google_ads_client_id=ads["client_id"],
            google_ads_client_secret=ads["client_secret"],
            google_ads_refresh_token=ads["refresh_token"],
            clarity_tokens={k: v.strip() for k, v in os.environ.items() if k.startswith("CLARITY_TOKEN_")},
        )
