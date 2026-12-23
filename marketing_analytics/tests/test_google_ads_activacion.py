import datetime
import io
import json
import sys

import responses

from marketing_analytics.config.schema import AppConfig, CuentaGoogleAds, GoogleAdsConfig
from marketing_analytics.config.secrets import Secrets
from marketing_analytics.connectors.google_ads.client import GoogleAdsClient
from marketing_analytics.connectors.google_ads.connector import GoogleAdsConnector
from marketing_analytics.connectors.registry import construir_conectores_activos
from marketing_analytics.main import main

_AUTORIZACION = {
    "type": "authorized_user", "client_id": "cid", "client_secret": "sec", "refresh_token": "ref",
}


@responses.activate
def test_sin_developer_token_no_manda_el_header_ni_page_size():
    cliente = GoogleAdsClient("a", "b", "c", obtener_token_fn=lambda *_: "t")
    responses.add(
        responses.POST,
        "https://googleads.googleapis.com/v26/customers/1/googleAds:search",
        json={"results": []},
    )
    cliente.obtener_metricas_por_campana("1", datetime.date(2026, 12, 1), datetime.date(2026, 12, 2))
    peticion = responses.calls[0].request
    assert "developer-token" not in peticion.headers
    assert "pageSize" not in json.loads(peticion.body)


def test_reutiliza_la_autorizacion_del_conector_de_claude(tmp_path, monkeypatch):
    carpeta = tmp_path / "google-ads-mcp"
    carpeta.mkdir()
    (carpeta / "autorizacion.json").write_text(json.dumps(_AUTORIZACION), encoding="utf-8")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    # Un valor suelto en el .env no se mezcla con la otra autorización.
    monkeypatch.setenv("GOOGLE_ADS_CLIENT_ID", "de-otro-proyecto")

    secrets = Secrets.from_env()

    assert (
        secrets.google_ads_client_id, secrets.google_ads_client_secret, secrets.google_ads_refresh_token,
    ) == ("cid", "sec", "ref")
    config = AppConfig.model_validate({
        "mailchimp": {"server_prefix": "us5", "enabled": False},
        "google_ads": {"enabled": True, "cuentas": [{"unidad": "CAINCO", "customer_id": "1"}]},
    })
    assert any(isinstance(c, GoogleAdsConnector) for c in construir_conectores_activos(config, secrets))


def test_historico_desde_amplia_el_rango_pero_nunca_lo_achica():
    rangos = []

    class Cliente:
        def obtener_metricas_por_campana(self, _id, desde, hasta):
            rangos.append(desde)
            return []

    config = GoogleAdsConfig(
        historico_desde=datetime.date(2026, 1, 1),
        cuentas=[CuentaGoogleAds(unidad="CAINCO", customer_id="1")],
    )
    conector = GoogleAdsConnector(config, "", "", "", "", cliente=Cliente())
    conector.fetch(datetime.date(2026, 12, 16), datetime.date(2026, 12, 23))
    conector.fetch(datetime.date(2025, 6, 1), datetime.date(2026, 12, 23))
    assert rangos == [datetime.date(2026, 1, 1), datetime.date(2025, 6, 1)]


def test_salida_redirigida_en_windows_no_rompe_la_corrida(monkeypatch):
    """Task Scheduler redirige a archivo: stdout queda en cp1252, sin '→'."""
    salida = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", salida)
    monkeypatch.setattr(sys, "stderr", io.TextIOWrapper(io.BytesIO(), encoding="cp1252"))
    try:
        main.callback("no-existe.yaml", None, None, None)
    except SystemExit:
        pass
    print("a → b")
    salida.flush()
    assert b"a ? b" in salida.buffer.getvalue()
