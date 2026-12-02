"""Free-tier web search adapter for company discovery.

Uses Tavily's no-card Researcher tier when configured. The adapter does not
enable paid upgrades, retries, crawling, extraction, or any other endpoint.
"""
from __future__ import annotations

import ipaddress
import re
from typing import Any
from urllib.parse import urlparse

import requests


TAVILY_SEARCH_URL = "https://api.tavily.com/search"
DEFAULT_TIMEOUT_SECONDS = 15
MAX_QUERY_CHARS = 1000
MAX_RESULT_CONTENT_CHARS = 6000


class FreeWebSearchError(RuntimeError):
    """Sanitized search failure; never includes request bodies or API keys."""


def _public_http_url(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip() or len(value) > 2048:
        return None
    try:
        parsed = urlparse(value.strip())
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username
            or parsed.password
        ):
            return None
        host = parsed.hostname.rstrip(".").casefold()
        if host in {"localhost", "localhost.localdomain"} or host.endswith((".localhost", ".local", ".internal")):
            return None
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            return None
        return value.strip()
    except (TypeError, ValueError):
        return None


def search_public_web(
    query: str,
    *,
    api_key: str,
    max_results: int = 10,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
    post: Any = requests.post,
) -> list[dict[str, str]]:
    """Run one basic Tavily search and return bounded, public URL evidence.

    Tavily's Basic Search uses one credit per request on the free Researcher
    plan. No paid fallback or automatic retry is attempted.
    """
    if not isinstance(api_key, str) or not api_key.strip():
        raise FreeWebSearchError("missing_free_search_api_key")
    if not isinstance(query, str):
        raise ValueError("invalid_search_query")
    normalized_query = re.sub(r"\\s+", " ", query).strip()
    if not normalized_query or len(normalized_query) > MAX_QUERY_CHARS:
        raise ValueError("invalid_search_query")
    if isinstance(max_results, bool) or not isinstance(max_results, int) or not 1 <= max_results <= 20:
        raise ValueError("invalid_search_result_limit")
    if isinstance(timeout, bool) or not isinstance(timeout, int) or not 1 <= timeout <= 30:
        raise ValueError("invalid_search_timeout")

    try:
        response = post(
            TAVILY_SEARCH_URL,
            json={
                "api_key": api_key.strip(),
                "query": normalized_query,
                "search_depth": "basic",
                "max_results": max_results,
                "include_answer": False,
                "include_raw_content": False,
            },
            timeout=timeout,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:
        # Keep upstream exception text/body out of logs and user-visible output.
        raise FreeWebSearchError(
            f"free_web_search_failed:{type(exc).__name__}"
        ) from None

    raw_results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(raw_results, list):
        raise FreeWebSearchError("invalid_free_search_response")

    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        url = _public_http_url(item.get("url"))
        if not url or url in seen:
            continue
        seen.add(url)
        title = re.sub(r"\\s+", " ", str(item.get("title") or "")).strip()[:300]
        content = re.sub(r"\\s+", " ", str(item.get("content") or "")).strip()
        results.append({
            "url": url,
            "title": title,
            "content": content[:MAX_RESULT_CONTENT_CHARS],
        })
        if len(results) >= max_results:
            break
    return results
