import contextlib
import io
import json
import os
import subprocess
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import httpx

from article_collator.__main__ import main


def entry(number: int) -> dict:
    return {
        "title": f"Article {number}",
        "feed": {"title": f"Publisher {number}"},
        "published_at": f"2027-01-{number:02}T00:00:00Z",
        "url": f"https://example.org/{number}",
    }


class MinifluxCommandTests(unittest.TestCase):
    def run_command(self, handler, environment=None):
        env = (
            {
                "MINIFLUX_URL": "https://miniflux.example.org/base/",
                "MINIFLUX_API_KEY": "secret",
            }
            if environment is None
            else environment
        )
        stdout, stderr = io.StringIO(), io.StringIO()
        client = httpx.Client(transport=httpx.MockTransport(handler))
        with (
            patch.dict(os.environ, env, clear=True),
            patch("article_collator.__main__.httpx.Client", return_value=client),
            contextlib.redirect_stdout(stdout),
            contextlib.redirect_stderr(stderr),
        ):
            result = main()
        return result, stdout.getvalue(), stderr.getvalue()

    def test_request_and_output_for_twenty_articles(self):
        def handler(request):
            self.assertEqual(request.method, "GET")
            self.assertEqual(request.url.path, "/base/v1/entries")
            self.assertEqual(request.headers["X-Auth-Token"], "secret")
            self.assertEqual(
                dict(request.url.params),
                {"limit": "20", "order": "published_at", "direction": "desc"},
            )
            return httpx.Response(
                200, json={"entries": [entry(n) for n in range(20, 0, -1)]}
            )

        result, output, error = self.run_command(handler)
        self.assertEqual((result, error), (0, ""))
        self.assertEqual(output.count("Title: "), 20)
        self.assertIn(
            "Title: Article 20\nPublisher: Publisher 20\n"
            "Date: 2027-01-20T00:00:00Z\nURL: https://example.org/20\n",
            output,
        )
        self.assertLess(
            output.index("Title: Article 20"), output.index("Title: Article 1\n")
        )

    def test_empty_and_fewer_entries(self):
        for entries in ([], [entry(2), entry(1)]):
            with self.subTest(entries=entries):
                result, output, error = self.run_command(
                    lambda request, entries=entries: httpx.Response(
                        200, json={"entries": entries}
                    )
                )
                self.assertEqual((result, error), (0, ""))
                if entries:
                    self.assertEqual(output.count("Title: "), 2)
                else:
                    self.assertEqual(output, "No articles found.\n")

    def test_configuration_errors_do_not_request_or_reveal_credentials(self):
        for env in (
            {},
            {"MINIFLUX_URL": "https://example.org", "MINIFLUX_API_KEY": " "},
            {
                "MINIFLUX_URL": "https://secret@example.org",
                "MINIFLUX_API_KEY": "secret",
            },
            {"MINIFLUX_URL": "example.org", "MINIFLUX_API_KEY": "secret"},
            {
                "MINIFLUX_URL": "https://example.org?token=secret",
                "MINIFLUX_API_KEY": "secret",
            },
        ):
            with self.subTest(env=env):
                result, output, error = self.run_command(
                    lambda request: self.fail("unexpected request"), env
                )
                self.assertEqual((result, output), (1, ""))
                self.assertIn("MINIFLUX_", error)
                self.assertNotIn("secret", error)

    def test_http_and_connection_errors_are_safe(self):
        def disconnected(request):
            raise httpx.ConnectError("secret", request=request)

        for handler, expected in (
            (lambda request: httpx.Response(401, text="secret"), "HTTP 401"),
            (
                lambda request: httpx.Response(
                    302, headers={"Location": "https://example.org"}
                ),
                "HTTP 302",
            ),
            (disconnected, "Could not connect"),
        ):
            with self.subTest(expected=expected):
                result, output, error = self.run_command(handler)
                self.assertEqual((result, output), (1, ""))
                self.assertIn(expected, error)
                self.assertNotIn("secret", error)

    def test_malformed_responses_fail_without_partial_output(self):
        for response in (
            httpx.Response(200, text="not JSON"),
            httpx.Response(200, json={}),
            httpx.Response(200, json={"entries": [entry(2), {"title": "incomplete"}]}),
            httpx.Response(200, json={"entries": [entry(1)] * 21}),
        ):
            with self.subTest(content=response.content):
                result, output, error = self.run_command(
                    lambda request, response=response: response
                )
                self.assertEqual((result, output), (1, ""))
                self.assertIn("invalid entries response", error)

    def test_module_command_against_local_http_server(self):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append((self.path, self.headers.get("X-Auth-Token")))
                body = json.dumps({"entries": [entry(1)]}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = threading.Thread(target=server.serve_forever)
            thread.start()
            try:
                env = os.environ | {
                    "MINIFLUX_URL": f"http://127.0.0.1:{server.server_port}/base",
                    "MINIFLUX_API_KEY": "test-key",
                    "NO_PROXY": "127.0.0.1",
                }
                result = subprocess.run(
                    [sys.executable, "-m", "article_collator"],
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertIn("Title: Article 1\nPublisher: Publisher 1\n", result.stdout)
        self.assertEqual(
            requests,
            [
                (
                    "/base/v1/entries?limit=20&order=published_at&direction=desc",
                    "test-key",
                )
            ],
        )


if __name__ == "__main__":
    unittest.main()
