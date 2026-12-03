"""App ndogo ya majaribio ya "Continue with Vault". Inafanya kazi kama msanidi mwingine yeyote."""
import os

from flask import Flask, redirect, render_template_string, request, session

from vault_login_flask import init_vault_login

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                  SESSION_COOKIE_SECURE=os.environ.get("APP_URL", "").startswith("https://"))

VAULT_URL = os.environ.get("VAULT_URL", "").rstrip("/")
CLIENT_ID = os.environ.get("VAULT_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("VAULT_CLIENT_SECRET", "")
APP_URL = os.environ.get("APP_URL", "").rstrip("/")
CALLBACK_PATH = "/auth/vault/callback"
MISSING = [n for n, v in (("VAULT_URL", VAULT_URL), ("VAULT_CLIENT_ID", CLIENT_ID),
                          ("VAULT_CLIENT_SECRET", CLIENT_SECRET), ("APP_URL", APP_URL),
                          ("SESSION_SECRET", app.secret_key)) if not v]


def on_login(user):
    session["vault_user"] = user          # app halisi ingetafuta/tengeneza mtumiaji kwa user["sub"] hapa
    return redirect("/")


if not MISSING:
    init_vault_login(app, vault_url=VAULT_URL, client_id=CLIENT_ID, client_secret=CLIENT_SECRET,
                     redirect_uri=APP_URL + CALLBACK_PATH, on_login=on_login)

PAGE = """<!doctype html><html lang="sw"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Jaribio la Continue with Vault</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:560px;margin:24px auto;padding:0 16px;color:#1f2328}
.card{border:1px solid #d0d7de;border-radius:10px;padding:16px;margin:0 0 14px}code{background:#eef1f4;padding:1px 5px;border-radius:5px;overflow-wrap:anywhere}
.btn{display:inline-block;padding:10px 16px;border-radius:8px;background:#1f883d;color:#fff;font-weight:600;text-decoration:none}
.ok{color:#1a7f37;font-weight:600}.bad{color:#cf222e;font-weight:600}li{margin:4px 0}</style></head><body>
<h1>Jaribio la Continue with Vault</h1>
{% if missing %}
<div class="card"><p class="bad">Bado haijawekwa kikamilifu.</p>
<p>Weka environment variables hizi kisha upakie app upya:</p><ul>{% for m in missing %}<li><code>{{ m }}</code></li>{% endfor %}</ul></div>
<div class="card"><p><strong>Callback URL ya kusajili kwenye Vault</strong> (Mipangilio &gt; Wasanidi):</p>
<p><code>{{ suggested }}</code></p>
<p class="small">Hii ni anwani ya app hii. Lazima ilingane herufi kwa herufi na ile utakayoandika kwenye Vault. Weka pia <code>APP_URL</code> = <code>{{ base }}</code></p></div>
{% elif user %}
<div class="card"><p class="ok">Imefanya kazi: umeingia kwa Vault.</p>
<ul>
<li>Kitambulisho (<code>sub</code>): <code>{{ user.get('sub', '') }}</code> {% if user.get('sub') %}<span class="ok">sawa</span>{% else %}<span class="bad">kimekosekana</span>{% endif %}</li>
<li>Jina: {{ user.get('name', '(halikuombwa)') }}</li>
<li>Username: {{ user.get('preferred_username', '(halikuombwa)') }}</li>
<li>Badge: {{ user.get('vault_badge') or '(hakuna)' }} {% if user.get('vault_verified') %}<span class="ok">imehakikiwa</span>{% endif %}</li>
<li>Barua pepe: {{ user.get('email', '(haikuombwa)') }} {% if user.get('email_verified') %}<span class="ok">imethibitishwa</span>{% endif %}</li>
</ul>
<p><a href="/logout">Toka</a></p></div>
{% else %}
<div class="card"><p>Bonyeza kitufe kujaribu mzunguko mzima wa kuingia.</p>
<p><a class="btn" href="/auth/vault/login">Continue with Vault</a></p></div>
{% endif %}
<p class="small" style="color:#59636e">Kama kuna kosa, litaonyeshwa kwenye ukurasa wa kosa kwa Kiswahili. Mwongozo: {{ vault or 'Vault yako' }}/developers</p>
</body></html>"""


@app.route("/")
def home():
    base = APP_URL or request.url_root.rstrip("/").replace("http://", "https://", 1)
    return render_template_string(PAGE, missing=MISSING, user=session.get("vault_user"),
                                  suggested=base + CALLBACK_PATH, base=base, vault=VAULT_URL)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")
