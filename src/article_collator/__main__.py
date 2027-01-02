import os
import sys
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx


class MinifluxError(Exception):
    pass


@dataclass(frozen=True)
class Article:
    title: str
    publisher: str
    published_at: str
    url: str


def configuration() -> tuple[str, str]:
    url = os.environ.get("MINIFLUX_URL", "").strip()
    api_key = os.environ.get("MINIFLUX_API_KEY", "").strip()
    if not url or not api_key:
        raise MinifluxError("Set both MINIFLUX_URL and MINIFLUX_API_KEY.")

    try:
        parsed = urlsplit(url)
        valid_port = parsed.port is None or 0 < parsed.port <= 65535
        valid_url = (
            parsed.scheme in ("http", "https")
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and not parsed.query
            and not parsed.fragment
            and valid_port
            and not any(char.isspace() for char in url)
        )
    except ValueError:
        valid_url = False
    if not valid_url:
        raise MinifluxError("MINIFLUX_URL must be a valid HTTP(S) base URL.")

    return url.rstrip("/"), api_key


def required_text(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError
    if not value.strip():
        raise ValueError
    return value


def fetch_articles(client: httpx.Client, url: str, api_key: str) -> list[Article]:
    try:
        response = client.get(
            f"{url}/v1/entries",
            headers={"X-Auth-Token": api_key},
            params={"limit": 20, "order": "published_at", "direction": "desc"},
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise MinifluxError(
            f"Miniflux returned HTTP {exc.response.status_code}."
        ) from exc
    except httpx.RequestError as exc:
        raise MinifluxError("Could not connect to Miniflux.") from exc
    except httpx.InvalidURL as exc:
        raise MinifluxError("MINIFLUX_URL must be a valid HTTP(S) base URL.") from exc

    try:
        data = response.json()
        if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
            raise TypeError
        entries = data["entries"]
        if len(entries) > 20:
            raise ValueError
        articles = []
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("feed"), dict):
                raise TypeError
            articles.append(
                Article(
                    required_text(entry.get("title")),
                    required_text(entry["feed"].get("title")),
                    required_text(entry.get("published_at")),
                    required_text(entry.get("url")),
                )
            )
        return articles
    except (ValueError, TypeError) as exc:
        raise MinifluxError("Miniflux returned an invalid entries response.") from exc


def main() -> int:
    try:
        url, api_key = configuration()
        with httpx.Client(timeout=10.0, follow_redirects=False) as client:
            articles = fetch_articles(client, url, api_key)
    except MinifluxError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not articles:
        print("No articles found.")
    for article in articles:
        print(f"Title: {article.title}")
        print(f"Publisher: {article.publisher}")
        print(f"Date: {article.published_at}")
        print(f"URL: {article.url}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
