from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from market_external_intelligence import (
    DEFAULT_FEEDS,
    _canonical_url,
    _fetch_feed,
    _parse_feed,
    match_external_signals_to_pains,
    run_market_intelligence_cycle,
)


RSS = b"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Test</title><item>
<title>New AI workflow automation for finance teams</title>
<link>https://publisher.example/story?utm_source=rss</link>
<description><![CDATA[<p>New software and automation for <b>finance</b> teams.</p>]]></description>
<pubDate>Fri, 04 Dec 2026 10:00:00 GMT</pubDate>
<source url="https://publisher.example">Publisher Daily</source>
</item></channel></rss>"""


class FakeQuery:
    def __init__(self, db, table):
        self.db = db
        self.table_name = table
        self.operation = "select"
        self.filters = []
        self.payload = None

    def select(self, fields):
        self.fields = fields
        return self

    def insert(self, payload):
        self.operation = "insert"
        self.payload = payload
        return self

    def update(self, payload):
        self.operation = "update"
        self.payload = payload
        return self

    def eq(self, key, value):
        self.filters.append(("eq", key, value))
        return self

    def in_(self, key, values):
        self.filters.append(("in", key, set(values)))
        return self

    def order(self, key, desc=False):
        self.ordering = (key, desc)
        return self

    def execute(self):
        rows = self.db.tables.setdefault(self.table_name, [])
        if self.operation == "insert":
            batch = self.payload if isinstance(self.payload, list) else [self.payload]
            inserted = []
            for item in batch:
                row = dict(item)
                row.setdefault("id", f"id-{len(rows) + 1}")
                rows.append(row)
                inserted.append(dict(row))
            return SimpleNamespace(data=inserted)
        selected = [
            row for row in rows
            if all(
                (row.get(key) == value if kind == "eq" else row.get(key) in value)
                for kind, key, value in self.filters
            )
        ]
        if self.operation == "update":
            for row in selected:
                row.update(self.payload)
            return SimpleNamespace(data=selected)
        if hasattr(self, "ordering"):
            key, desc = self.ordering
            selected.sort(key=lambda row: row.get(key) or "", reverse=desc)
        return SimpleNamespace(data=[dict(row) for row in selected])


class FakeDB:
    def __init__(self):
        self.tables = {
            "market_intelligence_sources": [
                {
                    "source_key": key,
                    "display_name": item["display_name"],
                    "feed_url": item["feed_url"],
                    "source_kind": item["source_kind"],
                    "topic_tags": [],
                    "enabled": True,
                }
                for key, item in DEFAULT_FEEDS.items()
            ],
            "market_intelligence_signals": [],
            "market_intelligence_runs": [],
        }

    def table(self, name):
        return FakeQuery(self, name)


def test_rss_parser_extracts_source_date_tags_and_canonical_url():
    source = {
        "source_key": "market_news_global",
        "display_name": "Global feed",
        "source_kind": "market_news",
        "topic_tags": ["market_demand"],
    }
    rows = _parse_feed(RSS, source)
    assert len(rows) == 1
    row = rows[0]
    assert row["source_url"] == "https://publisher.example/story"
    assert row["source_name"] == "Publisher Daily"
    assert row["published_at"] == "2026-12-04T10:00:00+00:00"
    assert "ai_technology" in row["topic_tags"]
    assert "finance" in row["topic_tags"]
    assert "finance" in row["summary"]


def test_atom_feed_is_supported():
    payload = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <title>New software technology</title>
      <link href="https://publisher.example/atom-story" rel="alternate"/>
      <summary>Software engineering and cloud technology</summary>
      <updated>2026-12-04T12:00:00Z</updated>
    </entry></feed>"""
    rows = _parse_feed(payload, {
        "source_key": "technology_software",
        "display_name": "Software research",
        "source_kind": "technology",
        "topic_tags": [],
    })
    assert len(rows) == 1
    assert rows[0]["source_url"] == "https://publisher.example/atom-story"
    assert rows[0]["published_at"] == "2026-12-04T12:00:00+00:00"


def test_canonical_url_rejects_non_https_and_private_addresses():
    assert _canonical_url("http://publisher.example/story") is None
    assert _canonical_url("https://127.0.0.1/admin") is None
    assert _canonical_url("https://publisher.example/story?utm_medium=x&id=2") == (
        "https://publisher.example/story?id=2"
    )


def test_feed_parser_rejects_entity_declarations():
    with pytest.raises(ValueError, match="entities_not_allowed"):
        _parse_feed(b"<!DOCTYPE rss [<!ENTITY x 'boom'>]><rss/>", {
            "source_key": "technology_ai",
            "display_name": "AI",
            "source_kind": "technology",
            "topic_tags": [],
        })


def test_fetch_rejects_non_allowlisted_feed_url():
    source = {
        "source_key": "market_news_global",
        "feed_url": "https://attacker.example/rss.xml",
        "source_kind": "market_news",
    }
    with pytest.raises(ValueError, match="not_allowlisted"):
        _fetch_feed(source, http_get=lambda *args, **kwargs: None)


def test_fetch_uses_etag_and_handles_not_modified():
    captured = {}
    source = {
        "source_key": "technology_ai",
        "feed_url": DEFAULT_FEEDS["technology_ai"]["feed_url"],
        "source_kind": "technology",
        "etag": '"abc"',
        "last_modified": "Fri, 04 Dec 2026 10:00:00 GMT",
    }

    def get(url, **kwargs):
        captured.update(kwargs)
        return SimpleNamespace(status_code=304, headers={}, content=b"")

    status, rows, validators = _fetch_feed(source, http_get=get)
    assert status == 304
    assert rows == []
    assert captured["headers"]["If-None-Match"] == '"abc"'
    assert validators["etag"] == '"abc"'


def test_external_signals_match_existing_pains_with_explainable_terms():
    signals = [{
        "id": "signal-1",
        "title": "AI automation improves invoice processing workflow",
        "summary": "Finance teams use software to reduce manual invoice work.",
        "source_url": "https://publisher.example/story",
        "source_kind": "technology",
        "topic_tags": ["ai_technology", "finance"],
    }]
    pains = [{
        "id": "pain-1",
        "lead_id": "company-1",
        "category": "finance",
        "statement": "Manual invoice processing creates delays for finance teams",
        "status": "hypothesis",
    }]
    matches = match_external_signals_to_pains(signals, pains)
    assert len(matches) == 1
    assert matches[0]["related_pains"][0]["pain_id"] == "pain-1"
    assert matches[0]["causality_established"] is False


def test_external_match_does_not_link_when_shared_terms_below_threshold():
    matches = match_external_signals_to_pains(
        [{"id": "s", "title": "Quantum astronomy", "summary": "", "topic_tags": []}],
        [{"id": "p", "lead_id": "c", "category": "finance", "statement": "Invoice processing"}],
    )
    assert matches == []


def test_cycle_fetches_all_enabled_feeds_and_deduplicates_article_url():
    db = FakeDB()
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        return SimpleNamespace(status_code=200, headers={"ETag": '"v1"'}, content=RSS)

    result = run_market_intelligence_cycle(
        db,
        http_get=get,
        now=datetime(2026, 12, 5, 12, tzinfo=timezone.utc),
    )

    assert result["status"] == "succeeded"
    assert result["sources_checked"] == len(DEFAULT_FEEDS)
    assert result["items_seen"] == len(DEFAULT_FEEDS)
    assert result["items_inserted"] == 1
    assert len(calls) == len(DEFAULT_FEEDS)
    assert len(db.tables["market_intelligence_signals"]) == 1
    assert len(db.tables["market_intelligence_runs"]) == 1
    assert db.tables["market_intelligence_runs"][0]["status"] == "succeeded"
    assert all(row["last_status"] == "ok" for row in db.tables["market_intelligence_sources"])



def test_external_signals_match_existing_company_dossier_facts_without_pain_record():
    signals = [{
        "id": "signal-dossier",
        "title": "AI automation improves production scheduling",
        "summary": "Manufacturing teams adopt new software for production planning.",
        "source_url": "https://publisher.example/production",
        "source_kind": "technology",
        "topic_tags": ["ai_technology", "manufacturing"],
    }]
    company_contexts = [{
        "company_id": "company-42",
        "company_name": "Acme Manufacturing",
        "dossier": {
            "summary": "Manufacturing company with complex production scheduling workflows.",
            "facts": [{
                "claim": "Production scheduling is coordinated manually across teams.",
                "supporting_sources": [{
                    "snippet": "Production scheduling is coordinated manually.",
                }],
            }],
        },
    }]

    matches = match_external_signals_to_pains(
        signals, [], company_contexts=company_contexts
    )

    assert len(matches) == 1
    assert matches[0]["related_pains"] == []
    assert matches[0]["related_companies"][0]["company_id"] == "company-42"
    assert "production" in matches[0]["related_companies"][0]["shared_terms"]
    assert matches[0]["causality_established"] is False
