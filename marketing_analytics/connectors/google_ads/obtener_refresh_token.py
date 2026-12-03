"""Script de un solo uso (manual): consigue el refresh_token de Google Ads.

A diferencia de GA4 (cuenta de servicio, sin login humano), la Google Ads
API solo da acceso a los datos de una cuenta mediante OAuth autorizado por
una persona con permiso en esa cuenta — no existe un modo "aplicación
sola" para esto. Por eso esto no es parte del pipeline automático: se
corre a mano, una sola vez (el refresh_token no vence con el tiempo, solo
si se revoca el acceso a mano en myaccount.google.com/permissions).

Uso:
    python -m marketing_analytics.connectors.google_ads.obtener_refresh_token

Requiere en el .env:
    GOOGLE_ADS_CLIENT_ID
    GOOGLE_ADS_CLIENT_SECRET

(sacados de Google Cloud Console > APIs & Services > Credentials > un
OAuth client ID de tipo "Desktop app", con la Google Ads API habilitada en
ese mismo proyecto).
"""
from __future__ import annotations

import os
import secrets
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

import requests
from dotenv import load_dotenv, set_key

PUERTO = 8766
REDIRECT_URI = f"http://localhost:{PUERTO}/callback"
SCOPES = "https://www.googleapis.com/auth/adwords"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"


class _ManejadorCallback(BaseHTTPRequestHandler):
    codigo: str | None = None
    state_esperado: str = ""

    def do_GET(self) -> None:  # noqa: N802 (nombre fijado por BaseHTTPRequestHandler)
        partes = urlparse(self.path)
        if partes.path != "/callback":
            self.send_response(404)
            self.end_headers()
            return

        params = parse_qs(partes.query)
        error = params.get("error", [None])[0]
        state_recibido = params.get("state", [None])[0]

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()

        if error:
            mensaje = params.get("error_description", [error])[0]
            self.wfile.write(
                f"<h1>Google rechazó la autorización</h1><p>{mensaje}</p>"
                "<p>Podés cerrar esta pestaña y volver a la terminal.</p>".encode("utf-8")
            )
            return

        if state_recibido != _ManejadorCallback.state_esperado:
            self.wfile.write(
                "<h1>Respuesta inesperada</h1><p>El 'state' no coincide — por seguridad, "
                "no se continúa. Volvé a correr el script.</p>".encode("utf-8")
            )
            return

        _ManejadorCallback.codigo = params.get("code", [None])[0]
        self.wfile.write(
            "<h1>Listo</h1><p>Ya podés cerrar esta pestaña y volver a la terminal.</p>".encode(
                "utf-8"
            )
        )

    def log_message(self, format: str, *args) -> None:  # silencia el log por request del server
        pass


def main() -> None:
    env_path = Path(".env")
    load_dotenv(dotenv_path=env_path if env_path.exists() else None)

    client_id = os.environ.get("GOOGLE_ADS_CLIENT_ID", "")
    client_secret = os.environ.get("GOOGLE_ADS_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        print(
            "Error: falta GOOGLE_ADS_CLIENT_ID y/o GOOGLE_ADS_CLIENT_SECRET en el .env "
            "(los sacás de Google Cloud Console > APIs & Services > Credentials, "
            "de un OAuth client ID tipo 'Desktop app').",
            file=sys.stderr,
        )
        sys.exit(1)

    state = secrets.token_urlsafe(16)
    _ManejadorCallback.state_esperado = state
    url_autorizacion = AUTH_URL + "?" + urlencode(
        {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": REDIRECT_URI,
            "scope": SCOPES,
            "state": state,
            # Sin esto Google solo manda refresh_token la PRIMERA vez que
            # la cuenta autoriza esta app — si ya se había autorizado antes
            # (por error, o probando) el canje de abajo no trae
            # refresh_token y hay que repetir el script sin entender por qué.
            "access_type": "offline",
            "prompt": "consent",
        }
    )

    servidor = HTTPServer(("localhost", PUERTO), _ManejadorCallback)
    hilo = threading.Thread(target=servidor.handle_request, daemon=True)
    hilo.start()

    print("Abriendo el navegador para que inicies sesión en Google y aceptes los permisos...")
    print(f"Si no se abre solo, pegá esta URL en el navegador:\n{url_autorizacion}\n")
    webbrowser.open(url_autorizacion)

    hilo.join(timeout=180)
    servidor.server_close()

    if not _ManejadorCallback.codigo:
        print(
            "No llegó ninguna autorización en 3 minutos (o falló). Volvé a correr el script.",
            file=sys.stderr,
        )
        sys.exit(1)

    respuesta = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": _ManejadorCallback.codigo,
            "redirect_uri": REDIRECT_URI,
            "client_id": client_id,
            "client_secret": client_secret,
        },
        timeout=30,
    )
    if respuesta.status_code != 200:
        print(
            f"Google rechazó el canje del código: {respuesta.status_code} {respuesta.text}",
            file=sys.stderr,
        )
        sys.exit(1)

    datos = respuesta.json()
    refresh_token = datos.get("refresh_token")
    if not refresh_token:
        print(
            "Google no devolvió un refresh_token. Entrá a "
            "https://myaccount.google.com/permissions, quitá el acceso de esta app si ya "
            "aparece, y volvé a correr el script.",
            file=sys.stderr,
        )
        sys.exit(1)

    if env_path.exists():
        set_key(str(env_path), "GOOGLE_ADS_REFRESH_TOKEN", refresh_token)
        print(f"Listo: GOOGLE_ADS_REFRESH_TOKEN guardado en {env_path}.")
    else:
        print("No encontré un .env en esta carpeta — copiá esto a mano:")
        print(f"GOOGLE_ADS_REFRESH_TOKEN={refresh_token}")

    print(
        "Este refresh_token no vence solo — sigue sirviendo hasta que se revoque el acceso "
        "a mano en myaccount.google.com/permissions."
    )


if __name__ == "__main__":
    main()
