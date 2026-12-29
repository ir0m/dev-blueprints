"""Single-owner passkey gateway. The proxy target is fixed for each loopback listener.

Modes:
- private: Every route requires Tailscale owner + WebAuthn passkey session, and forwards X-Irom-Token.
- public-admin: Public GET/HEAD routes require no authentication and never receive X-Irom-Token.
  /admin, /api/admin, and all non-GET/HEAD requests require a WebAuthn passkey session (and Tailscale
  owner when configured) and receive X-Irom-Token.
"""
import argparse
import hashlib
import html
import json
import os
import posixpath
import secrets
import sqlite3
import time
from pathlib import Path
from urllib.parse import quote, urlsplit
from contextlib import closing

import aiohttp
from aiohttp import web
from webauthn import (generate_registration_options, generate_authentication_options, options_to_json,
                      verify_registration_response, verify_authentication_response)
from webauthn.helpers import base64url_to_bytes
from webauthn.helpers.structs import (AuthenticatorSelectionCriteria, PublicKeyCredentialDescriptor,
                                     ResidentKeyRequirement, UserVerificationRequirement)
from studio.tailnet import discover

# HTTPS, gateway, private application, application environment variable, label, mode
SERVICES = {
    "journal": (10001, 18310, 8310, "JOURNAL_PROXY_TOKEN", "日々の手帳", "private"),
    "studio": (10002, 18321, 8321, "STUDIO_PROXY_TOKEN", "irom Studio", "private"),
    "study": (8443, 14173, 4173, "STUDY_PROXY_TOKEN", "学習管理", "private"),
    "portfolio": (3443, 13000, 3000, "PORTFOLIO_PROXY_TOKEN", "ポートフォリオ", "public-admin"),
    "preview": (3444, 13010, 3010, "PREVIEW_PROXY_TOKEN", "開発プレビュー", "private"),
    "feed": (443, 18000, 8000, "FEED_PROXY_TOKEN", "YourFeed", "private"),
}
DATA = Path.home() / "data" / "passkeys"
CONFIG = Path.home() / ".config" / "irom"
UV = UserVerificationRequirement.REQUIRED
BASE_POLICY = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"}
POLICY = {"Cache-Control": "private, no-store", **BASE_POLICY}
ADMIN_PREFIXES = ("/admin", "/api/admin")


def digest(value):
    return hashlib.sha256(value.encode()).digest()


def normalize_path(raw_path, decoded_path):
    raw_only = raw_path.split("?", 1)[0]
    lower_raw = raw_only.lower()
    if ("\\" in decoded_path or "//" in raw_only or "%2e" in lower_raw
            or "%2f" in lower_raw or "%5c" in lower_raw
            or ".." in decoded_path.split("/") or ".." in raw_only.split("/")):
        raise web.HTTPBadRequest()
    return posixpath.normpath(decoded_path)


def is_admin_path(norm_path):
    return any(norm_path == prefix or norm_path.startswith(prefix + "/") for prefix in ADMIN_PREFIXES)


def database(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS passkeys(id BLOB PRIMARY KEY, key BLOB, count INTEGER)")
    db.execute("CREATE TABLE IF NOT EXISTS invites(token BLOB PRIMARY KEY, expires INTEGER)")
    db.commit()
    return db


def invite(path):
    code = secrets.token_urlsafe(32)
    with closing(database(path)) as db, db:
        db.execute("DELETE FROM invites")
        db.execute("INSERT INTO invites VALUES (?,?)", (digest(code), time.time() + 600))
    return code


def make_app(service, origin, owner, token, db_path, target, references=None, mode=None):
    spec = SERVICES[service]
    mode = mode or spec[5]
    if mode not in ("private", "public-admin"):
        raise ValueError("不明な認証モードです")
    if not token or len(token) < 32:
        raise ValueError("認証ゲートウェイのトークン設定が不足しています")
    if mode == "private" and not owner:
        raise ValueError("個人の作業アプリには本人アカウント設定が必要です")
    parsed = urlsplit(origin)
    if parsed.scheme not in ("https", "http") or not parsed.netloc or not parsed.hostname:
        raise ValueError("有効なオリジンを指定してください")
    authority, rp = parsed.netloc, parsed.hostname
    label = spec[4]
    post_login = "/admin" if mode == "public-admin" else "/"
    cookie = "__Host-irom-" + service
    sessions, requests = {}, {}
    db = database(db_path)
    app = web.Application(client_max_size=16 * 1024 * 1024)

    async def resources(app):
        nonlocal client
        async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar(), trust_env=False,
                                         timeout=aiohttp.ClientTimeout(total=None, sock_connect=5, sock_read=300)) as client:
            yield
        db.close()

    client = None
    app.cleanup_ctx.append(resources)

    async def ceremony(req, stage):
        if req.method != 'POST' or req.content_type != 'application/json':
            raise web.HTTPForbidden()
        try:
            body = await req.json()
            now = time.time()
            if stage == "begin":
                register = bool(body.get('invite'))
                credentials = [PublicKeyCredentialDescriptor(id=row[0]) for row in db.execute('SELECT id FROM passkeys')]
                if register:
                    code = digest(body['invite'])
                    if not db.execute("SELECT 1 FROM invites WHERE token=? AND expires>?", (code, now)).fetchone():
                        raise web.HTTPForbidden()
                    options = generate_registration_options(
                        rp_id=rp, rp_name="irom", user_name="irom-" + service, user_display_name=label,
                        user_id=digest("irom-" + service), exclude_credentials=credentials,
                        authenticator_selection=AuthenticatorSelectionCriteria(
                            user_verification=UV, resident_key=ResidentKeyRequirement.REQUIRED))
                elif credentials:
                    code = None
                    options = generate_authentication_options(rp_id=rp, allow_credentials=credentials, user_verification=UV)
                else:
                    raise web.HTTPConflict()
                if len(requests) >= 64:
                    raise web.HTTPTooManyRequests()
                rid = secrets.token_urlsafe(32)
                requests[rid] = (now + 120, options.challenge, code)
                return web.json_response({"id": rid, "publicKey": json.loads(options_to_json(options))}, headers=POLICY)
            if stage != "finish":
                raise web.HTTPNotFound()
            _, challenge, code = requests.pop(body['id'])
            value = body["credential"]
            checks = dict(credential=value, expected_challenge=challenge, expected_origin=origin,
                          expected_rp_id=rp, require_user_verification=True)
            with db:
                if code:
                    result = verify_registration_response(**checks)
                    if db.execute("DELETE FROM invites WHERE token=? AND expires>?", (code, now)).rowcount != 1:
                        raise web.HTTPForbidden()
                    db.execute("INSERT INTO passkeys VALUES (?,?,?)",
                               (result.credential_id, result.credential_public_key, result.sign_count))
                else:
                    handle = base64url_to_bytes(value["rawId"])
                    row = db.execute("SELECT key,count FROM passkeys WHERE id=?", (handle,)).fetchone()
                    if not row:
                        raise web.HTTPForbidden()
                    key, count = row
                    result = verify_authentication_response(**checks, credential_public_key=key,
                                                            credential_current_sign_count=count)
                    db.execute("UPDATE passkeys SET count=? WHERE id=?", (result.new_sign_count, handle))
        except web.HTTPException:
            raise
        except sqlite3.OperationalError:
            raise web.HTTPServiceUnavailable()
        except Exception:
            # No credential, invitation or client data in error responses or logs.
            raise web.HTTPForbidden() from None
        response = web.json_response({"ok": True}, headers=POLICY)
        if len(sessions) >= 32:
            sessions.pop(next(iter(sessions)))
        key = secrets.token_urlsafe(32)
        sessions[digest(key)] = (time.time() + 43200,)
        response.set_cookie(cookie, key, secure=True, httponly=True, samesite="Strict", path="/", max_age=43200)
        return response

    async def forward(req, authenticated):
        # Rebuild outbound headers. Never forward cookies, user-supplied identity or internal tokens.
        headers = {name: req.headers[name] for name in
                   ("Accept", "Content-Type", "Range", "If-Range", "Last-Event-ID", "Origin") if name in req.headers}
        headers.update({"Host": authority, "X-Forwarded-Proto": parsed.scheme, "Accept-Encoding": "identity"})
        if authenticated:
            headers["X-Irom-Token"] = token
            if owner:
                headers["Tailscale-User-Login"] = owner
        try:
            async with client.request(req.method, f"http://127.0.0.1:{target}" + req.rel_url.path_qs,
                                      headers=headers, data=await req.read(), allow_redirects=False) as upstream:
                allowed_headers = {"content-type", "content-disposition", "content-range",
                                   "accept-ranges", "content-security-policy"}
                if not authenticated:
                    allowed_headers.add("cache-control")
                out = {k: v for k, v in upstream.headers.items() if k.lower() in allowed_headers}
                policy = BASE_POLICY if not authenticated else POLICY
                if not authenticated and not any(k.lower() == "cache-control" for k in out):
                    out["Cache-Control"] = "public, max-age=60"
                response = web.StreamResponse(status=upstream.status, headers={**out, **policy})
                await response.prepare(req)
                async for chunk in upstream.content.iter_any():
                    await response.write(chunk)
                return response
        except (aiohttp.ClientError, TimeoutError):
            raise web.HTTPBadGateway() from None

    async def handle(req):
        if req.headers.getall("Host", []) != [authority]:
            raise web.HTTPForbidden()
        path = normalize_path(req.raw_path, req.path)
        passkey_route = path == "/_passkey" or path.startswith("/_passkey/")
        public_read = (mode == "public-admin" and not passkey_route
                       and req.method in ("GET", "HEAD") and not is_admin_path(path))
        if public_read:
            return await forward(req, authenticated=False)

        if owner and req.headers.getall("Tailscale-User-Login", []) != [owner]:
            raise web.HTTPForbidden()
        if req.headers.get("Sec-Fetch-Site") == "cross-site" and req.method != "GET":
            raise web.HTTPForbidden()
        if req.method not in ("GET", "HEAD") and req.headers.getall("Origin", []) != [origin]:
            raise web.HTTPForbidden()

        now = time.time()
        for table in (sessions, requests):
            for k in list(table):
                if table[k][0] <= now:
                    del table[k]
        sid = digest(req.cookies.get(cookie, ""))
        if path in ("/_passkey/begin", "/_passkey/finish"):
            return await ceremony(req, path.rsplit("/", 1)[1])
        if path in ("/_passkey/logout", "/api/auth/logout", "/api/admin/logout") and req.method == "POST":
            sessions.pop(sid, None)
            response = web.json_response({"ok": True}, headers=POLICY)
            response.del_cookie(cookie, path="/", secure=True, httponly=True)
            return response
        if path == "/_passkey/login" or sid not in sessions:
            if req.method != "GET" or path.startswith("/api/") or "text/html" not in req.headers.get("Accept", ""):
                raise web.HTTPUnauthorized()
            page = (Path(__file__).with_name("passkey.html").read_text()
                    .replace("APP_NAME", label)
                    .replace("POST_LOGIN_PATH", post_login))
            return web.Response(text=page, content_type="text/html", headers={
                **POLICY, "Content-Security-Policy": "default-src 'none'; connect-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"})
        if passkey_route:
            if path != "/_passkey/files" or references is None or req.method != "GET":
                raise web.HTTPNotFound()
            return files_page(references, req.query.get("file"))
        return await forward(req, authenticated=True)

    app.router.add_route("*", "/{path:.*}", handle)
    return app


def files_page(root, name):
    allowed = {}
    if root.is_dir() and not root.is_symlink():
        for p in sorted(root.rglob("*")):
            if p.suffix.lower() in {".md", ".png", ".pdf", ".svg"} and p.resolve() == p and p.is_file():
                allowed[p.relative_to(root).as_posix()] = p
    if name is not None:
        if name not in allowed:
            raise web.HTTPNotFound()
        if name.endswith(".md"):
            body = '<a href="?">一覧へ</a><pre>' + html.escape(allowed[name].read_text()) + '</pre>'
        else:
            return web.FileResponse(allowed[name], headers={**POLICY, "Content-Type": "application/octet-stream",
                "Content-Disposition": "attachment; filename*=UTF-8''" + quote(allowed[name].name)})
    else:
        body = '<h1>参考資料</h1>' + ''.join('<p><a href="?file=' + quote(n) + '">' + html.escape(n) + '</a></p>' for n in allowed)
    return web.Response(text='<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                        '<style>body{max-width:48rem;margin:auto;padding:24px;color:#1d3f72}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:16px/1.8 system-ui}</style>'
                        '<a href="/">アプリへ</a>' + body, headers={**POLICY, "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'"}, content_type="text/html")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["configure", "link", "serve", "revoke-all"])
    parser.add_argument("service", choices=SERVICES)
    parser.add_argument("--public-origin", help="公開ポートフォリオ用の HTTPS オリジン（例: https://portfolio.example.com）")
    args = parser.parse_args()
    name = args.service
    public, port, target, var, _, mode = SERVICES[name]
    db = DATA / (name + ".sqlite3")
    DATA.mkdir(parents=True, exist_ok=True)
    public_origin = args.public_origin or (os.environ.get("PORTFOLIO_PUBLIC_ORIGIN") if name == "portfolio" else None)
    if public_origin:
        if mode != "public-admin":
            raise SystemExit("--public-origin は公開ポートフォリオ（portfolio）でのみ指定できます")
        parsed = urlsplit(public_origin.rstrip("/"))
        if parsed.scheme != "https" or not parsed.netloc or parsed.path:
            raise SystemExit("--public-origin は https://<host> 形式で指定してください")
        origin = f"{parsed.scheme}://{parsed.netloc}".lower()
        login = None
    else:
        authority, login = discover(public)
        origin = "https://" + authority
    if args.command == "configure":
        CONFIG.mkdir(parents=True, exist_ok=True)
        filename = CONFIG / (name + ".env")
        with filename.open("x") as f:
            print(var + "=" + secrets.token_hex(32), file=f)
            if name == "journal":
                print("JOURNAL_PUBLIC_URLS=" + origin, file=f)
            if name == "portfolio" and public_origin:
                print("PORTFOLIO_PUBLIC_ORIGIN=" + origin, file=f)
        print(filename)
    elif args.command == "link":
        print(origin + "/_passkey/login#" + invite(db))
    elif args.command == "revoke-all":
        with closing(database(db)) as conn, conn:
            conn.execute("DELETE FROM invites")
            conn.execute("DELETE FROM passkeys")
        print("セッションを破棄するためゲートウェイを再起動してください。")
    else:
        references = {"journal": "self-management", "study": "study-hub"}.get(name)
        root = DATA.parent / references / "references" if references else None
        app = make_app(name, origin, login, os.environ[var], db, target, root, mode=mode)
        web.run_app(app, host="127.0.0.1", port=port, access_log=None)


if __name__ == "__main__":
    main()
