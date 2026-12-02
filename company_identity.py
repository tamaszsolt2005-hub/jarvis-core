"""Canonical company identity primitives shared by JARVIS domains.

The database lead UUID remains the durable company_id. This module only
normalizes identity values; it never merges records or chooses an identity.
"""
from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit


def normalize_company_name(value: str | None) -> str:
    """Return the comparison key used for company-name aliases."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip().casefold()


def normalize_company_domain(value: str | None) -> str:
    """Normalize a website/domain to a lowercase IDNA hostname without www.

    Accepts a bare hostname or an HTTP(S) URL. Paths, queries, fragments,
    default ports, a trailing DNS dot and a leading www are not identity data.
    Invalid or non-web values return an empty string.
    """
    raw = str(value or "").strip()
    if not raw or any(char.isspace() for char in raw):
        return ""
    candidate = raw if "://" in raw else f"//{raw}"
    try:
        parsed = urlsplit(candidate)
        if parsed.scheme and parsed.scheme.casefold() not in {"http", "https"}:
            return ""
        if parsed.username or parsed.password:
            return ""
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        return ""
    if not host:
        return ""
    host = host.rstrip(".").casefold()
    if not host:
        return ""
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        return ""
    if port is not None and port not in {80, 443}:
        # Non-default ports may identify a different service; do not silently
        # collapse them into the canonical company website identity.
        return ""
    host = host.removeprefix("www.")
    if not host or len(host) > 253:
        return ""
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass
    labels = host.split(".")
    if len(labels) < 2 or any(
        not label or len(label) > 63
        or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
        for label in labels
    ):
        return ""
    return host


def company_identity_payload(
    *, company_id: str, canonical_name: str | None, canonical_domain: str | None
) -> dict[str, str]:
    """Build the stable cross-module identity reference without creating data."""
    if not str(company_id or "").strip():
        raise ValueError("company_id is required.")
    name = normalize_company_name(canonical_name)
    domain = normalize_company_domain(canonical_domain)
    if not name and not domain:
        raise ValueError("A canonical company name or domain is required.")
    return {
        "company_id": str(company_id),
        "canonical_name": name,
        "canonical_domain": domain,
    }
