import responses

from marketing_analytics.connectors.google_ads.auth import obtener_token

_TOKEN_URL = "https://oauth2.googleapis.com/token"


@responses.activate
def test_obtener_token_cambia_el_refresh_token_por_un_access_token():
    responses.add(
        responses.POST,
        _TOKEN_URL,
        json={"access_token": "un-access-token", "expires_in": 3599},
        status=200,
    )

    token = obtener_token("mi-client-id", "mi-client-secret", "mi-refresh-token")

    assert token == "un-access-token"
    peticion = responses.calls[0].request
    cuerpo = peticion.body
    if isinstance(cuerpo, bytes):
        cuerpo = cuerpo.decode("utf-8")
    assert "client_id=mi-client-id" in cuerpo
    assert "refresh_token=mi-refresh-token" in cuerpo
    assert "grant_type=refresh_token" in cuerpo
