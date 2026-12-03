import datetime

import responses

from marketing_analytics.connectors.google_ads.client import GoogleAdsClient

BASE = "https://googleads.googleapis.com/v26"


def _token_falso(client_id: str, client_secret: str, refresh_token: str) -> str:
    """Evita depender de un refresh_token real (y de la llamada de red a
    Google para cambiarlo) solo para probar la forma de la consulta y el
    mapeo de la respuesta."""
    return "fake-token"


@responses.activate
def test_obtener_metricas_por_campana_mapea_filas_de_google_ads():
    cliente = GoogleAdsClient(
        "client-id", "client-secret", "refresh-token", "dev-token",
        obtener_token_fn=_token_falso,
    )
    responses.add(
        responses.POST,
        f"{BASE}/customers/1234567890/googleAds:search",
        json={
            "results": [
                {
                    "campaign": {"id": "111", "name": "Campaña A"},
                    "metrics": {
                        "impressions": "1000", "clicks": "50",
                        "costMicros": "25000000", "conversions": 3.5,
                    },
                    "segments": {"date": "2026-07-15"},
                },
                {
                    "campaign": {"id": "222", "name": "Campaña B"},
                    "metrics": {
                        "impressions": "500", "clicks": "10",
                        "costMicros": "9990000", "conversions": 0,
                    },
                    "segments": {"date": "2026-07-15"},
                },
            ]
        },
        status=200,
    )

    filas = cliente.obtener_metricas_por_campana(
        "123-456-7890", datetime.date(2026, 7, 15), datetime.date(2026, 7, 15)
    )

    assert filas == [
        {
            "fecha": datetime.date(2026, 7, 15),
            "campana_id": "111",
            "campana": "Campaña A",
            "impresiones": 1000,
            "clics": 50,
            "costo": 25.0,
            "conversiones": 3.5,
        },
        {
            "fecha": datetime.date(2026, 7, 15),
            "campana_id": "222",
            "campana": "Campaña B",
            "impresiones": 500,
            "clics": 10,
            "costo": 9.99,
            "conversiones": 0.0,
        },
    ]
    # El customer_id de la URL va sin guiones, aunque se lo pasamos con
    # guiones (así lo muestra Google Ads en pantalla).
    assert responses.calls[0].request.url == f"{BASE}/customers/1234567890/googleAds:search"


@responses.activate
def test_sin_resultados_en_el_rango_devuelve_lista_vacia():
    cliente = GoogleAdsClient(
        "client-id", "client-secret", "refresh-token", "dev-token",
        obtener_token_fn=_token_falso,
    )
    responses.add(
        responses.POST,
        f"{BASE}/customers/1234567890/googleAds:search",
        json={},  # Google Ads no manda "results" cuando el rango no tiene datos
        status=200,
    )

    filas = cliente.obtener_metricas_por_campana(
        "1234567890", datetime.date(2026, 7, 15), datetime.date(2026, 7, 15)
    )

    assert filas == []


@responses.activate
def test_sigue_la_paginacion_con_page_token():
    cliente = GoogleAdsClient(
        "client-id", "client-secret", "refresh-token", "dev-token",
        obtener_token_fn=_token_falso,
    )
    responses.add(
        responses.POST,
        f"{BASE}/customers/1234567890/googleAds:search",
        json={
            "results": [
                {
                    "campaign": {"id": "111", "name": "Campaña A"},
                    "metrics": {"impressions": "10", "clicks": "1", "costMicros": "1000000", "conversions": 0},
                    "segments": {"date": "2026-07-15"},
                },
            ],
            "nextPageToken": "pagina-2",
        },
        status=200,
    )
    responses.add(
        responses.POST,
        f"{BASE}/customers/1234567890/googleAds:search",
        json={
            "results": [
                {
                    "campaign": {"id": "222", "name": "Campaña B"},
                    "metrics": {"impressions": "20", "clicks": "2", "costMicros": "2000000", "conversions": 0},
                    "segments": {"date": "2026-07-16"},
                },
            ],
        },
        status=200,
    )

    filas = cliente.obtener_metricas_por_campana(
        "1234567890", datetime.date(2026, 7, 15), datetime.date(2026, 7, 16)
    )

    assert len(filas) == 2
    assert filas[0]["campana_id"] == "111"
    assert filas[1]["campana_id"] == "222"
    assert len(responses.calls) == 2
    import json as _json

    segunda_peticion = _json.loads(responses.calls[1].request.body)
    assert segunda_peticion["pageToken"] == "pagina-2"


@responses.activate
def test_usa_el_token_que_devuelve_obtener_token_fn():
    llamadas = []

    def token_fn(client_id, client_secret, refresh_token):
        llamadas.append((client_id, client_secret, refresh_token))
        return "un-token-cualquiera"

    cliente = GoogleAdsClient(
        "mi-client-id", "mi-client-secret", "mi-refresh-token", "mi-dev-token",
        obtener_token_fn=token_fn,
    )
    responses.add(
        responses.POST, f"{BASE}/customers/999/googleAds:search",
        json={"results": []}, status=200,
    )

    cliente.obtener_metricas_por_campana("999", datetime.date(2026, 7, 1), datetime.date(2026, 7, 1))

    assert llamadas == [("mi-client-id", "mi-client-secret", "mi-refresh-token")]
    peticion = responses.calls[0].request
    assert peticion.headers["Authorization"] == "Bearer un-token-cualquiera"
    assert peticion.headers["developer-token"] == "mi-dev-token"


@responses.activate
def test_manda_login_customer_id_cuando_hay_cuenta_administradora():
    cliente = GoogleAdsClient(
        "client-id", "client-secret", "refresh-token", "dev-token",
        login_customer_id="999-888-7777",
        obtener_token_fn=_token_falso,
    )
    responses.add(
        responses.POST, f"{BASE}/customers/1234567890/googleAds:search",
        json={"results": []}, status=200,
    )

    cliente.obtener_metricas_por_campana(
        "1234567890", datetime.date(2026, 7, 1), datetime.date(2026, 7, 1)
    )

    assert responses.calls[0].request.headers["login-customer-id"] == "9998887777"
