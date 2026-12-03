"""Isolated contract tests for the one-shot provider smoke command.

All provider clients and network calls are replaced with fakes; these tests never
spend provider credits or contact external services.
"""
from __future__ import annotations

import json
import sys
from types import ModuleType, SimpleNamespace

import pytest

import provider_integration_smoke as smoke


def _fake_genai(monkeypatch, *, response=None, init_error=None, generate_error=None):
    calls = {}
    google = ModuleType("google")
    google.__path__ = []
    genai = ModuleType("google.genai")
    types = ModuleType("google.genai.types")

    class HttpRetryOptions:
        def __init__(self, *, attempts):
            calls["retry_attempts"] = attempts

    class HttpOptions:
        def __init__(self, *, retry_options):
            calls["http_retry_options"] = retry_options

    class GenerateContentConfig:
        def __init__(self, **kwargs):
            calls["generate_config"] = kwargs

    types.HttpRetryOptions = HttpRetryOptions
    types.HttpOptions = HttpOptions
    types.GenerateContentConfig = GenerateContentConfig

    class Models:
        def generate_content(self, **kwargs):
            calls["generate_kwargs"] = kwargs
            if generate_error:
                raise generate_error
            return response

    class Client:
        def __init__(self, **kwargs):
            calls["client_kwargs"] = kwargs
            if init_error:
                raise init_error
            self.models = Models()

    genai.Client = Client
    google.genai = genai
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", types)
    return calls


def _response(*, text="Example Ltd is a public company.", retrieved=True):
    metadata = (
        SimpleNamespace(
            url_metadata=[SimpleNamespace(
                retrieved_url="https://example.com/about",
                url_retrieval_status=SimpleNamespace(name="URL_RETRIEVAL_STATUS_SUCCESS"),
            )]
        )
        if retrieved else SimpleNamespace(url_metadata=[])
    )
    return SimpleNamespace(
        text=text,
        candidates=[SimpleNamespace(url_context_metadata=metadata)],
        usage_metadata=SimpleNamespace(prompt_token_count=12, candidates_token_count=8),
    )


def test_model_name_normalization_handles_default_alias_and_whitespace():
    assert smoke._normalized_model_name("") == smoke.DEFAULT_GEMINI_MODEL
    assert smoke._normalized_model_name("gemini-2.5-flash") == smoke.DEFAULT_GEMINI_MODEL
    assert smoke._normalized_model_name("gemini-2.5-pro") == smoke.DEFAULT_GEMINI_MODEL
    assert smoke._normalized_model_name(" custom-model ") == "custom-model"


@pytest.mark.parametrize("value", [None, "", "  "])
def test_smoke_failure_rejects_missing_provider_configuration(value):
    with pytest.raises(ValueError, match="missing_provider_configuration"):
        smoke.run_smoke(tavily_key=value or "", gemini_key="key", model="model")


def test_smoke_success_uses_exactly_one_request_per_provider(monkeypatch):
    tavily_calls = []
    monkeypatch.setattr(
        smoke, "search_public_web",
        lambda *args, **kwargs: tavily_calls.append((args, kwargs)) or [
            {"url": "https://example.com/about"}
        ],
    )
    genai_calls = _fake_genai(monkeypatch, response=_response())

    result = smoke.run_smoke(tavily_key="tavily", gemini_key="gemini", model="test-model")

    assert result["status"] == "both_providers_succeeded"
    assert result["tavily"]["requests"] == result["gemini"]["requests"] == 1
    assert result["database_writes"] == result["automatic_retries"] == 0
    assert result["gemini"]["url_context_retrievals"] == 1
    assert result["gemini"]["prompt_tokens"] == 12
    assert result["gemini"]["output_tokens"] == 8
    assert len(tavily_calls) == 1
    assert genai_calls["retry_attempts"] == 1
    assert genai_calls["generate_kwargs"]["model"] == "test-model"
    assert genai_calls["generate_config"]["tools"] == [{"url_context": {}}]
    assert "google_search_grounding" in result and result["google_search_grounding"] is False


def test_tavily_exception_is_sanitized(monkeypatch):
    monkeypatch.setattr(smoke, "search_public_web", lambda *_a, **_k: (_ for _ in ()).throw(
        RuntimeError("secret provider response")
    ))
    with pytest.raises(smoke.SmokeFailure) as caught:
        smoke.run_smoke(tavily_key="t", gemini_key="g", model="m")
    assert caught.value.phase == "tavily_basic_search"
    assert "secret provider response" not in str(caught.value)


def test_empty_tavily_result_stops_before_gemini(monkeypatch):
    monkeypatch.setattr(smoke, "search_public_web", lambda *_a, **_k: [])
    with pytest.raises(smoke.SmokeFailure) as caught:
        smoke.run_smoke(tavily_key="t", gemini_key="g", model="m")
    assert caught.value.phase == "tavily_result_validation"


def test_gemini_initialization_and_generation_errors_are_sanitized(monkeypatch):
    monkeypatch.setattr(smoke, "search_public_web", lambda *_a, **_k: [{"url": "https://example.com"}])
    _fake_genai(monkeypatch, init_error=RuntimeError("secret init"))
    with pytest.raises(smoke.SmokeFailure) as caught:
        smoke.run_smoke(tavily_key="t", gemini_key="g", model="m")
    assert caught.value.phase == "gemini_client_initialization"

    _fake_genai(monkeypatch, generate_error=RuntimeError("secret generate"))
    with pytest.raises(smoke.SmokeFailure) as caught:
        smoke.run_smoke(tavily_key="t", gemini_key="g", model="m")
    assert caught.value.phase == "gemini_url_context_generate"


def test_empty_gemini_text_and_unconfirmed_url_retrieval_fail_closed(monkeypatch):
    monkeypatch.setattr(smoke, "search_public_web", lambda *_a, **_k: [{"url": "https://example.com"}])
    _fake_genai(monkeypatch, response=_response(text="  "))
    with pytest.raises(smoke.SmokeFailure) as caught:
        smoke.run_smoke(tavily_key="t", gemini_key="g", model="m")
    assert caught.value.phase == "gemini_response_validation"

    _fake_genai(monkeypatch, response=_response(retrieved=False))
    with pytest.raises(smoke.SmokeFailure) as caught:
        smoke.run_smoke(tavily_key="t", gemini_key="g", model="m")
    assert caught.value.phase == "gemini_url_context_validation"


def test_field_and_failure_status_parsing_are_bounded():
    assert smoke._field({"value": 1}, "value") == 1
    assert smoke._field(SimpleNamespace(value=2), "value") == 2
    assert smoke._field({}, "missing", "fallback") == "fallback"
    assert smoke.SmokeFailure("phase", SimpleNamespace(status_code=503)).http_status == 503
    assert smoke.SmokeFailure("phase", SimpleNamespace(code=999)).http_status is None
    assert smoke.SmokeFailure("phase", RuntimeError()).http_status is None


def test_main_success_prints_only_sanitized_result(monkeypatch, capsys):
    monkeypatch.setenv("TAVILY_API_KEY", "t")
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-2.5-flash")
    monkeypatch.setattr(smoke, "run_smoke", lambda **kwargs: {
        "status": "both_providers_succeeded", "database_writes": 0
    })
    assert smoke.main() == 0
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "both_providers_succeeded"


def test_main_reports_sanitized_provider_and_unexpected_failures(monkeypatch, capsys):
    monkeypatch.setattr(smoke, "run_smoke", lambda **_kwargs: (_ for _ in ()).throw(
        smoke.SmokeFailure("gemini_url_context_generate", RuntimeError("private detail"))
    ))
    assert smoke.main() == 1
    output = json.loads(capsys.readouterr().out)
    assert output["phase"] == "gemini_url_context_generate"
    assert "private detail" not in capsys.readouterr().out

    monkeypatch.setattr(smoke, "run_smoke", lambda **_kwargs: (_ for _ in ()).throw(
        RuntimeError("private detail")
    ))
    assert smoke.main() == 1
    output = json.loads(capsys.readouterr().out)
    assert output["phase"] == "preflight_or_response_validation"
    assert output["error_code"] == "redacted"
