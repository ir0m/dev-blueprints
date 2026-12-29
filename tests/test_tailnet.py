import json
from email.message import Message
from http.client import HTTPConnection
from http.server import HTTPServer
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

from studio.__main__ import Handler
from studio.catalog import digest, dump
from studio.tailnet import origin, owner


class TailnetTest(TestCase):
    def setUp(self):
        self.data = {"Self": {"DNSName": "machine.example.ts.net.", "UserID": 12},
                     "BackendState": "Running", "User": {"12": {"LoginName": "owner@example.org"}}}
        self.headers = Message()
        self.server = owner(self.data, 10002)
        self.headers["Host"] = self.server[0]

    def test_require_owner_even_for_local_host(self):
        self.assertIsNone(origin(self.headers, 8321, self.server))
        self.headers["Tailscale-User-Login"] = "owner@example.org"
        self.assertEqual(origin(self.headers, 8321, self.server), "https://machine.example.ts.net:10002")
        self.headers.replace_header("Host", "127.0.0.1:8321")
        self.assertEqual(origin(self.headers, 8321, self.server), "https://machine.example.ts.net:10002")
        self.headers.replace_header("Tailscale-User-Login", "other@example.org")
        self.assertIsNone(origin(self.headers, 8321, self.server))
        self.assertIsNone(origin(self.headers, 8321, None))

    def test_wrong_host_and_duplicate_identity(self):
        self.headers["Tailscale-User-Login"] = "owner@example.org"
        self.headers.replace_header("Host", "other.example.ts.net:10002")
        self.assertIsNone(origin(self.headers, 8321, self.server))
        self.headers.replace_header("Host", self.server[0])
        self.headers["Tailscale-User-Login"] = "owner@example.org"
        self.assertIsNone(origin(self.headers, 8321, self.server))

    def test_tagged_machine(self):
        self.data["Self"]["Tags"] = ["tag:server"]
        with self.assertRaises(ValueError):
            owner(self.data, 10002)

    def test_proxy_requests(self):
        with HTTPServer(("127.0.0.1", 0), Handler) as server, \
                patch("studio.__main__.current", return_value=[]), \
                patch("studio.__main__.changes", return_value={"changed": True}) as change:
            server.tailnet = self.server
            worker = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
            worker.start()
            headers = {"Host": self.server[0], "Content-Type": "application/json"}
            body = json.dumps({"revisionCatalog": digest(dump([])), "action": "theme"})

            def request(method):
                client = HTTPConnection(*server.server_address, timeout=3)
                try:
                    client.request(method, "/" if method == "GET" else "/api/change",
                                   None if method == "GET" else body, headers)
                    response = client.getresponse()
                    response.read()
                    return response.status
                finally:
                    client.close()

            try:
                self.assertEqual(request("GET"), 403)
                headers["Origin"] = "https://" + self.server[0]
                headers["Tailscale-User-Login"] = "other@example.org"
                self.assertEqual(request("POST"), 403)
                headers["Tailscale-User-Login"] = "owner@example.org"
                self.assertEqual(request("GET"), 200)
                headers["Origin"] = "https://other.example.org"
                self.assertEqual(request("POST"), 403)
                change.assert_not_called()
                headers["Origin"] = "https://" + self.server[0]
                self.assertEqual(request("POST"), 200)
                change.assert_called_once()
            finally:
                server.shutdown()
                worker.join()

    def test_proxy_token_enforcement(self):
        token = "t" * 64
        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            server.tailnet = self.server
            server.proxy_token = token
            worker = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
            worker.start()

            def call(path, extra=None):
                client = HTTPConnection(*server.server_address, timeout=3)
                try:
                    headers = {"Host": self.server[0], "Tailscale-User-Login": "owner@example.org", **(extra or {})}
                    client.request("GET", path, None, headers)
                    res = client.getresponse()
                    res.read()
                    return res.status
                finally:
                    client.close()

            try:
                self.assertEqual(call("/api/health"), 200)
                self.assertEqual(call("/"), 401)
                self.assertEqual(call("/", {"X-Irom-Token": "wrong"}), 401)
                self.assertEqual(call("/", {"X-Irom-Token": token}), 200)
            finally:
                server.shutdown()
                worker.join()
