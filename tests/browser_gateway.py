"""Run via gateway requirements + Playwright. Local test owner and synthetic data only."""
import asyncio
import socket
import sys
import tempfile
from pathlib import Path

from aiohttp import web, ClientSession
from playwright.async_api import async_playwright
from yarl import URL

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway import make_app, invite


async def start(app):
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    return runner, runner.addresses[0][1]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def test_private_work_app(root):
    token = "A" * 64
    owner = "example@example.org"
    seen = []

    async def upstream(req):
        assert req.headers["X-Irom-Token"] == token
        assert "Cookie" not in req.headers
        seen.append(req.path)
        return web.Response(text="private workspace")

    api = web.Application()
    api.router.add_route("*", "/{path:.*}", upstream)
    backend, port = await start(api)
    public = free_port()
    origin = f"http://localhost:{public}"
    db = root / "journal-keys.db"
    code = invite(db)
    refs = root / "refs"
    refs.mkdir()
    (refs / "example.md").write_text("<script>alert(1)</script>")
    proxy = make_app("journal", origin, owner, token, db, port, refs)
    runner = web.AppRunner(proxy)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", public).start()
    try:
        async with ClientSession() as client:
            assert (await client.get(origin)).status == 403
            headers = {"Tailscale-User-Login": owner}
            assert (await client.get(origin + "/api/test", headers=headers)).status == 401
            assert (await client.post(origin + "/_passkey/begin", json={}, headers=headers)).status == 403
            headers["Origin"] = origin
            assert (await client.post(origin + "/_passkey/begin", json={"invite": "wrong"}, headers=headers)).status == 403
            assert not seen
        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page(extra_http_headers={"Tailscale-User-Login": owner, "X-Irom-Token": "forged"})
            page.set_default_timeout(5000)
            page.on("pageerror", lambda err: print(str(err)))
            cdp = await page.context.new_cdp_session(page)
            await cdp.send("WebAuthn.enable")
            await cdp.send("WebAuthn.addVirtualAuthenticator", {"options": {
                "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
                "hasUserVerification": True, "isUserVerified": True, "automaticPresenceSimulation": True}})
            try:
                await page.goto(origin + "/_passkey/login#" + code)
                await page.get_by_role("button").click()
                await page.get_by_text("private workspace").wait_for()
                assert await page.evaluate("""async () => (await fetch('/_passkey/begin',{method:'POST',
                headers:{'Content-Type':'application/json'},body:JSON.stringify({invite:location.hash.slice(1)||'bad'})})).status""") == 403
                assert await page.evaluate("""async code => (await fetch('/_passkey/begin',{method:'POST',
                headers:{'Content-Type':'application/json'},body:JSON.stringify({invite:code})})).status""", code) == 403
                await page.goto(origin + "/_passkey/files?file=example.md")
                assert "<script>" in await page.locator("pre").inner_text()
                await page.goto(origin + "/")
                assert await page.evaluate("async () => (await fetch('/api/auth/logout',{method:'POST'})).ok")
                await page.goto(origin + "/work#keep")
                await page.get_by_role("button").click()
                await page.get_by_text("private workspace").wait_for()
                assert page.url.endswith("/work#keep")
                assert any(c["secure"] and c["httpOnly"] and c["sameSite"] == "Strict" for c in await page.context.cookies())
            finally:
                await browser.close()
    finally:
        await runner.cleanup()
        await backend.cleanup()


async def test_public_portfolio_with_passkey_admin(root):
    token = "B" * 64
    seen = []

    async def upstream(req):
        authed = req.headers.get("X-Irom-Token")
        assert "Cookie" not in req.headers
        seen.append((req.method, req.path, authed))
        if req.path.startswith("/admin") or req.path.startswith("/api/admin") or req.method != "GET":
            assert authed == token
            return web.Response(text="portfolio admin panel")
        assert authed is None
        assert "Tailscale-User-Login" not in req.headers
        return web.Response(text="public portfolio page")

    api = web.Application()
    api.router.add_route("*", "/{path:.*}", upstream)
    backend, port = await start(api)
    public = free_port()
    origin = f"http://localhost:{public}"
    db = root / "portfolio-keys.db"
    code = invite(db)
    # Public internet mode (owner=None): public reads open, admin strictly requires passkey.
    proxy = make_app("portfolio", origin, None, token, db, port)
    runner = web.AppRunner(proxy)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", public).start()
    try:
        async with ClientSession() as client:
            # 1. Public viewing works without auth, and forged headers are stripped.
            res = await client.get(origin + "/articles/hello",
                                   headers={"X-Irom-Token": "forged", "Tailscale-User-Login": "spoof@example.org"})
            assert res.status == 200 and await res.text() == "public portfolio page"
            # 2. Admin routes & mutating methods are blocked when unauthenticated.
            assert (await client.get(origin + "/api/admin/posts")).status == 401
            assert (await client.post(origin + "/api/admin/posts", headers={"Origin": origin})).status == 401
            assert (await client.post(origin + "/articles", headers={"Origin": origin})).status == 401
            # 3. Path traversal / encoding tricks cannot bypass admin protection (sent raw via encoded=True).
            assert (await client.get(URL(origin + "/%61dmin", encoded=True), headers={"Accept": "application/json"})).status == 401
            assert (await client.get(URL(origin + "//admin", encoded=True), headers={"Accept": "application/json"})).status == 400
            assert (await client.get(URL(origin + "/articles/%2e%2e/admin", encoded=True), headers={"Accept": "application/json"})).status == 400
            # Verify none of the admin attempts hit upstream.
            assert all(path == "/articles/hello" for _, path, _ in seen)

        async with async_playwright() as p:
            browser = await p.chromium.launch()
            page = await browser.new_page()
            page.set_default_timeout(5000)
            cdp = await page.context.new_cdp_session(page)
            await cdp.send("WebAuthn.enable")
            await cdp.send("WebAuthn.addVirtualAuthenticator", {"options": {
                "protocol": "ctap2", "transport": "internal", "hasResidentKey": True,
                "hasUserVerification": True, "isUserVerified": True, "automaticPresenceSimulation": True}})
            try:
                # Public page renders directly with no passkey prompt.
                await page.goto(origin + "/")
                await page.get_by_text("public portfolio page").wait_for()
                # /admin renders passkey login page when signed out.
                await page.goto(origin + "/admin")
                await page.get_by_role("button", name="パスキーで開く").wait_for()
                # Register passkey via invite link -> lands on /admin.
                await page.goto(origin + "/_passkey/login#" + code)
                await page.get_by_role("button", name="パスキーを登録").click()
                await page.get_by_text("portfolio admin panel").wait_for()
                assert page.url.endswith("/admin")
                # Admin write API succeeds while signed in.
                assert await page.evaluate(
                    "async () => (await fetch('/api/admin/posts', {method:'POST'})).status"
                ) == 200
                # Logout locks /admin again, while public / stays open.
                assert await page.evaluate("async () => (await fetch('/api/admin/logout', {method:'POST'})).ok")
                await page.goto(origin + "/admin")
                await page.get_by_role("button", name="パスキーで開く").wait_for()
                await page.goto(origin + "/")
                await page.get_by_text("public portfolio page").wait_for()
            finally:
                await browser.close()
    finally:
        await runner.cleanup()
        await backend.cleanup()


async def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        await test_private_work_app(root)
        await test_public_portfolio_with_passkey_admin(root)
    print("PASS: private work app (passkey required) & public portfolio (public read / passkey admin)")


if __name__ == "__main__":
    asyncio.run(main())
