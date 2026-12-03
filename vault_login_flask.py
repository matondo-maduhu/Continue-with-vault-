"""
Continue with Vault: weka faili hii kwenye app yako ya Flask.

    from vault_login_flask import init_vault_login

    app.secret_key = "..."                       # inahitajika kwa session

    def on_login(user):
        # user ni dict: sub, name, preferred_username, email, email_verified, vault_badge, vault_verified
        # (kulingana na scope ulizoomba). Tafuta au tengeneza mtumiaji wako kwa user["sub"], kisha umwingize.
        session["user_sub"] = user["sub"]
        return redirect("/")

    init_vault_login(
        app,
        vault_url="https://VAULT-YAKO",          # anwani ya Vault, bila "/" mwishoni
        client_id="vault_xxxxxxxx",
        client_secret="...",                     # SIRI: iweke kwenye environment variable, si kwenye code
        redirect_uri="https://APP-YAKO/auth/vault/callback",   # lazima ilingane na uliyosajili
        on_login=on_login,
    )

Kitufe chako kiunganishe na:  /auth/vault/login
Hakuna maktaba za ziada: Flask na Python 3.8+ tu.
"""
import base64
import hashlib
import hmac
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request

from flask import abort, redirect, request, session


def _b64u(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as err:
        try:
            body = json.loads(err.read().decode())
        except ValueError:
            body = {}
        raise RuntimeError(body.get("error_description") or body.get("error") or f"HTTP {err.code}")


def init_vault_login(app, *, vault_url, client_id, client_secret, redirect_uri, on_login,
                     scope="openid profile email", login_path="/auth/vault/login",
                     callback_path="/auth/vault/callback"):
    vault_url = vault_url.rstrip("/")

    @app.route(login_path, endpoint="vault_login")
    def vault_login():
        state = secrets.token_urlsafe(24)
        verifier = secrets.token_urlsafe(48)                    # PKCE: herufi 64
        session["vault_oauth"] = {"state": state, "verifier": verifier}
        query = urllib.parse.urlencode({
            "response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
            "scope": scope, "state": state,
            "code_challenge": _b64u(hashlib.sha256(verifier.encode()).digest()),
            "code_challenge_method": "S256",
        })
        return redirect(f"{vault_url}/oauth/authorize?{query}")

    @app.route(callback_path, endpoint="vault_callback")
    def vault_callback():
        saved = session.pop("vault_oauth", None)                # inatumika mara moja tu
        if request.args.get("error"):
            return f"Kuingia kwa Vault kumeshindikana: {request.args.get('error')}", 400
        if not saved or not hmac.compare_digest(saved["state"], request.args.get("state", "")):
            abort(400, "state si sahihi: anza kuingia upya")
        code = request.args.get("code", "")
        if not code:
            abort(400, "code haipo")
        try:
            tokens = _http(f"{vault_url}/oauth/token", data=urllib.parse.urlencode({
                "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri,
                "client_id": client_id, "client_secret": client_secret,
                "code_verifier": saved["verifier"],
            }).encode(), headers={"Content-Type": "application/x-www-form-urlencoded"})
            user = _http(f"{vault_url}/oauth/userinfo",
                         headers={"Authorization": "Bearer " + tokens["access_token"]})
        except RuntimeError as err:
            return f"Vault imekataa: {err}", 400
        return on_login(user)
