import datetime
import json

import pytest
import responses

from marketing_analytics.config.schema import AppConfig, ClarityConfig, SeoConfig
from marketing_analytics.config.secrets import Secrets
from marketing_analytics.connectors.clarity.connector import ClarityConnector
from marketing_analytics.connectors.registry import construir_conectores_activos
from marketing_analytics.connectors.seo.client import SeoClient
from marketing_analytics.connectors.seo.connector import SeoConnector

D = datetime.date
_URL_CLARITY = "https://www.clarity.ms/export-data/api/v1/project-live-insights"
_SEO = SeoConfig(sitios=[{
    "unidad": "Web", "propiedad": "sc-domain:x.org", "prefijo": "https://www.x.org/",
}])


@responses.activate
def test_seo_filtra_el_subdominio_y_junta_variantes_de_la_misma_pagina(conn):
    def responder(peticion):
        cuerpo = json.loads(peticion.body)
        filtro = cuerpo["dimensionFilterGroups"][0]["filters"][0]
        assert filtro["expression"] == "https://www.x.org/"
        filas = {
            ("date",): [{"keys": ["2026-12-01"], "clicks": 5, "impressions": 50, "position": 4.0}],
            ("query", "page"): [{"keys": ["curso", "https://www.x.org/c/"], "clicks": 3, "impressions": 10, "position": 2.0}],
            ("page",): [
                {"keys": ["https://www.x.org/c/"], "clicks": 3, "impressions": 10, "position": 2.0},
                {"keys": ["https://www.x.org/c/?utm=1"], "clicks": 1, "impressions": 30, "position": 6.0},
            ],
        }[tuple(cuerpo["dimensions"])]
        return 200, {}, json.dumps({"rows": filas})

    responses.add_callback(
        responses.POST,
        "https://www.googleapis.com/webmasters/v3/sites/sc-domain%3Ax.org/searchAnalytics/query",
        callback=responder,
    )
    conector = SeoConnector(_SEO, "", cliente=SeoClient("", obtener_token_fn=lambda: "t"))
    for _ in range(2):  # repetir la corrida no duplica
        conector.upsert(conn, conector.fetch(D(2026, 12, 16), D(2026, 12, 23)))

    pagina = conn.execute("SELECT * FROM seo_metricas_mensuales WHERE consulta = ''").fetchall()
    assert len(pagina) == 1
    assert (pagina[0]["pagina"], pagina[0]["clics"], pagina[0]["posicion"]) == ("/c/", 4, 5.0)
    assert conn.execute("SELECT COUNT(*) FROM seo_metricas_diarias").fetchone()[0] == 1


_CLARITY = ClarityConfig(proyectos=[{"unidad": "Innova", "token_env": "CLARITY_TOKEN_INNOVA"}])
_SIN_DIMENSION = [
    {"metricName": "Traffic", "information": [{
        "totalSessionCount": "56", "totalBotSessionCount": "13", "distinctUserCount": "34", "pagesPerSessionPercentage": 6.75}]},
    {"metricName": "DeadClickCount", "information": [{"sessionsCount": "56", "sessionsWithMetricPercentage": 21.43}]},
    {"metricName": "ScrollDepth", "information": [{"averageScrollDepth": 70.82}]},
    {"metricName": "EngagementTime", "information": [{"totalTime": "324", "activeTime": "180"}]},
    {"metricName": "Browser", "information": [{"name": "Chrome", "sessionsCount": "50"}]},
]


@responses.activate
def test_clarity_guarda_el_total_y_las_paginas(conn):
    responses.add(responses.GET, _URL_CLARITY, json=_SIN_DIMENSION)
    responses.add(responses.GET, _URL_CLARITY, json=[{"metricName": "Traffic", "information": [
        {"totalSessionCount": "20", "totalBotSessionCount": "0", "Url": "https://i.org/fi/?a=1"},
        {"totalSessionCount": "10", "totalBotSessionCount": "0", "Url": "https://i.org/fi/"},
    ]}])
    conector = ClarityConnector(_CLARITY, {"CLARITY_TOKEN_INNOVA": "secreto"})
    conector.upsert(conn, conector.fetch(D(2026, 12, 1), D(2026, 12, 23)))

    total = conn.execute("SELECT * FROM clarity_capturas WHERE pagina = ''").fetchone()
    assert (total["sesiones"], total["usuarios"], total["scroll"], total["tiempo_activo"]) == (56, 34, 70.82, 180)
    assert total["clics_fallidos"] == pytest.approx(12, abs=0.1)
    assert conn.execute("SELECT sesiones FROM clarity_capturas WHERE pagina = '/fi/'").fetchone()[0] == 30
    assert "numOfDays=1" in responses.calls[0].request.url


@responses.activate
def test_clarity_los_lunes_cubre_el_fin_de_semana_y_el_cupo_agotado_no_es_falla():
    responses.add(responses.GET, _URL_CLARITY, status=429)
    conector = ClarityConnector(_CLARITY, {"CLARITY_TOKEN_INNOVA": "x"})
    assert conector.fetch(D(2026, 12, 1), D(2026, 12, 21)) == []
    assert "numOfDays=3" in responses.calls[0].request.url
    assert len(responses.calls) == 1  # sin reintentos: gastarían el cupo diario


@responses.activate
def test_clarity_token_vencido_se_informa_y_token_faltante_se_omite():
    responses.add(responses.GET, _URL_CLARITY, status=401, body="no")
    with pytest.raises(RuntimeError, match="Innova"):
        ClarityConnector(_CLARITY, {"CLARITY_TOKEN_INNOVA": "x"}).fetch(D(2026, 12, 1), D(2026, 12, 23))
    assert ClarityConnector(_CLARITY, {}).fetch(D(2026, 12, 1), D(2026, 12, 23)) == []


def test_registro_y_tokens_desde_el_entorno(monkeypatch):
    monkeypatch.setenv("CLARITY_TOKEN_INNOVA", " abc ")
    monkeypatch.setenv("GOOGLE_SERVICE_ACCOUNT_JSON_PATH", "x.json")
    secrets = Secrets.from_env()
    assert secrets.clarity_tokens == {"CLARITY_TOKEN_INNOVA": "abc"}
    config = AppConfig.model_validate({
        "mailchimp": {"server_prefix": "us5", "enabled": False},
        "seo": {"enabled": True}, "clarity": {"enabled": True},
    })
    assert {"seo", "clarity"} <= {c.nombre for c in construir_conectores_activos(config, secrets)}
