import pytest

from free_web_search import (
    FreeWebSearchError,
    MAX_RESULT_CONTENT_CHARS,
    TAVILY_SEARCH_URL,
    search_public_web,
)


class FakeResponse:
    def __init__(self, payload=None, error=None):
        self.payload = payload or {}
        self.error = error

    def raise_for_status(self):
        if self.error:
            raise self.error

    def json(self):
        return self.payload


def test_basic_search_uses_one_bounded_free_tier_request():
    calls = []

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return FakeResponse({
            "results": [{
                "url": "https://example.com/about",
                "title": "Example Company",
                "content": "Public company profile",
            }]
        })

    result = search_public_web(
        "manufacturing companies in Hungary",
        api_key="test-key",
        max_results=5,
        post=post,
    )

    assert result == [{
        "url": "https://example.com/about",
        "title": "Example Company",
        "content": "Public company profile",
    }]
    assert len(calls) == 1
    assert calls[0][0] == TAVILY_SEARCH_URL
    assert calls[0][1]["json"]["search_depth"] == "basic"
    assert calls[0][1]["json"]["max_results"] == 5
    assert calls[0][1]["json"]["include_raw_content"] is False
    assert calls[0][1]["timeout"] == 15


@pytest.mark.parametrize("url", [
    "file:///etc/passwd",
    "http://127.0.0.1/admin",
    "http://localhost/private",
    "https://service.internal/data",
    "https://user:password@example.com/",
])
def test_search_drops_non_public_or_unsafe_urls(url):
    result = search_public_web(
        "test query",
        api_key="test-key",
        post=lambda *_args, **_kwargs: FakeResponse({
            "results": [{"url": url, "title": "unsafe", "content": "ignore"}]
        }),
    )
    assert result == []


def test_search_deduplicates_and_bounds_result_content():
    long_content = "x" * (MAX_RESULT_CONTENT_CHARS + 500)
    result = search_public_web(
        "test query",
        api_key="test-key",
        max_results=3,
        post=lambda *_args, **_kwargs: FakeResponse({
            "results": [
                {"url": "https://example.com/a", "content": long_content},
                {"url": "https://example.com/a", "content": "duplicate"},
                {"url": "https://example.org/b", "content": "second"},
            ]
        }),
    )
    assert len(result) == 2
    assert len(result[0]["content"]) == MAX_RESULT_CONTENT_CHARS


def test_missing_key_fails_before_network_call():
    def unexpected_post(*_args, **_kwargs):
        pytest.fail("No network call is allowed without an API key")

    with pytest.raises(FreeWebSearchError, match="missing_free_search_api_key"):
        search_public_web("test", api_key="", post=unexpected_post)


def test_provider_failure_does_not_expose_upstream_message_or_key():
    def failing_post(*_args, **_kwargs):
        raise RuntimeError("secret-key-and-provider-body")

    with pytest.raises(FreeWebSearchError) as caught:
        search_public_web("test", api_key="secret-key", post=failing_post)
    assert "secret-key" not in str(caught.value)
    assert "provider-body" not in str(caught.value)


@pytest.mark.parametrize("query", ["", "  ", "x" * 1001, None])
def test_invalid_query_is_rejected_before_network_call(query):
    def unexpected_post(*_args, **_kwargs):
        pytest.fail("Invalid query must not call the provider")

    with pytest.raises(ValueError, match="invalid_search_query"):
        search_public_web(query, api_key="test-key", post=unexpected_post)


def test_invalid_result_limit_is_rejected():
    with pytest.raises(ValueError, match="invalid_search_result_limit"):
        search_public_web("test", api_key="test-key", max_results=21)
