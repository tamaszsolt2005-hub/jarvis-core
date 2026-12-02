import pytest

from company_identity import (
    company_identity_payload,
    normalize_company_domain,
    normalize_company_name,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("HTTPS://WWW.Example.COM/path?q=1#top", "example.com"),
        ("www.example.com/", "example.com"),
        ("Example.COM.", "example.com"),
        ("https://example.com:443/about", "example.com"),
        ("bücher.de", "xn--bcher-kva.de"),
        ("", ""),
        ("not a domain", ""),
        ("ftp://example.com", ""),
        ("https://user:pass@example.com", ""),
        ("example.com:8443", ""),
    ],
)
def test_normalize_company_domain(raw, expected):
    assert normalize_company_domain(raw) == expected


def test_normalize_company_name_uses_casefold_and_whitespace():
    assert normalize_company_name("  ACME   GmbH\t") == "acme gmbh"


def test_company_identity_payload_keeps_lead_uuid_as_company_id():
    identity = company_identity_payload(
        company_id="4ec6f99b-1ef2-4c0b-9d65-f17a8e3d29c1",
        canonical_name=" ACME GmbH ",
        canonical_domain="HTTPS://WWW.Acme.example/",
    )
    assert identity == {
        "company_id": "4ec6f99b-1ef2-4c0b-9d65-f17a8e3d29c1",
        "canonical_name": "acme gmbh",
        "canonical_domain": "acme.example",
    }


def test_company_identity_payload_requires_identity():
    with pytest.raises(ValueError):
        company_identity_payload(company_id="company-1", canonical_name="", canonical_domain="")
