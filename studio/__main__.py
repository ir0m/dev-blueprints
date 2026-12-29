import argparse
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from .catalog import ROOT, digest, dump, publish, require
from .tailnet import discover, origin
from .projects import changes, current, listing


def valid_token(value):
    return (isinstance(value, str) and len(value) >= 32
            and value.isascii() and value.isprintable() and not any(c.isspace() for c in value))


def assets(root=ROOT):
    skills = []
    skills_dir = root / "skills"
    if skills_dir.is_dir():
        for folder in sorted(skills_dir.iterdir()):
            skill_md = folder / "SKILL.md"
            if folder.is_dir() and skill_md.is_file():
                text = skill_md.read_text(encoding="utf-8")
                desc = ""
                for line in text.splitlines():
                    if line.startswith("description:"):
                        desc = line.split(":", 1)[1].strip()
                        break
                skills.append({
                    "id": folder.name,
                    "name": folder.name,
                    "path": f"skills/{folder.name}/SKILL.md",
                    "description": desc,
                    "content": text,
                })
    prompts = []
    prompts_index = root / "prompts" / "index.json"
    if prompts_index.is_file():
        for item in json.loads(prompts_index.read_text(encoding="utf-8")).get("prompts", []):
            file_path = root / "prompts" / item["file"]
            content = file_path.read_text(encoding="utf-8") if file_path.is_file() else ""
            prompts.append({**item, "path": f"prompts/{item['file']}", "content": content})
    typst = []
    typst_index = root / "typst" / "index.json"
    if typst_index.is_file():
        for item in json.loads(typst_index.read_text(encoding="utf-8")).get("templates", []):
            file_path = root / "typst" / item["file"]
            content = file_path.read_text(encoding="utf-8") if file_path.is_file() else ""
            typst.append({**item, "path": f"typst/{item['file']}", "content": content})
    return {"skills": skills, "prompts": prompts, "typst": typst}


def state():
    orgs = current()
    catalog = json.loads((ROOT / "irom-catalog.json").read_text())
    versions = {o["id"] + "/" + t["id"]: t["version"] for o in catalog["organizations"] for t in o["templates"]}
    return {"orgs": orgs, "revision": digest(dump(orgs)), "projects": listing(), "versions": versions, "assets": assets()}


class Handler(BaseHTTPRequestHandler):
    def send(self, value, kind="application/json", status=200):
        data = (dump(value) if kind == "application/json" else value).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(data)

    def expected_origin(self):
        return origin(self.headers, self.server.server_port, self.server.tailnet)

    def has_proxy_token(self):
        token = getattr(self.server, "proxy_token", None)
        if token is None:
            return True
        supplied = self.headers.get_all("X-Irom-Token", [])
        return len(supplied) == 1 and hmac.compare_digest(supplied[0], token)

    def do_GET(self):
        if self.path == "/api/health":
            return self.send({"status": "ok"})
        if not self.has_proxy_token():
            return self.send({"error": "passkey_gateway_required"}, status=401)
        if not self.expected_origin():
            return self.send_error(403)
        if self.path == "/api/state":
            return self.send(state())
        routes = {"/irom-ui.css": ("irom-ui.css", "text/css"), "/irom-theme.css": ("irom-theme.css", "text/css"),
                  "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                  "/style.css": ("style.css", "text/css")}
        if self.path not in routes:
            return self.send_error(404)
        name, kind = routes[self.path]
        self.send((ROOT / "ui" / name).read_text(), kind)

    def do_POST(self):
        if not self.has_proxy_token():
            return self.send({"error": "passkey_gateway_required"}, status=401)
        expected = self.expected_origin()
        if (not expected or self.headers.get_all("Origin", []) != [expected]
                or self.headers.get_content_type() != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            require(0 < size <= 1_000_000)
            body = json.loads(self.rfile.read(size))
            if self.path == "/api/refresh":
                publish(current())
                return self.send(state())
            require(body["revisionCatalog"] == digest(dump(current())), "他の画面で更新されました。再読み込みしてください")
            if self.path == "/api/catalog":
                publish(body["orgs"])
                return self.send(state())
            if self.path == "/api/change":
                return self.send(changes(ROOT, body))
            return self.send_error(404)
        except (KeyError, TypeError, ValueError, OSError, AttributeError) as e:
            self.send({"error": str(e) or "更新できませんでした"}, status=400)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8320)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--tailscale-https-port", type=int)
    parser.add_argument("--require-proxy-token", action="store_true")
    args = parser.parse_args()
    publish(current())
    if not args.publish:
        token = os.environ.get("STUDIO_PROXY_TOKEN") or None
        if args.require_proxy_token and not valid_token(token):
            raise SystemExit("STUDIO_PROXY_TOKEN（32文字以上）を設定してください")
        if token is not None and not valid_token(token):
            raise SystemExit("STUDIO_PROXY_TOKEN の形式が正しくありません")
        with HTTPServer(("127.0.0.1", args.port), Handler) as server:
            server.tailnet = discover(args.tailscale_https_port) if args.tailscale_https_port is not None else None
            server.proxy_token = token
            print("https://" + server.tailnet[0] if server.tailnet else f"http://127.0.0.1:{server.server_port}", flush=True)
            server.serve_forever()
