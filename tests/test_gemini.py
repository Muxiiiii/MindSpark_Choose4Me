from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from core import llm


@pytest.fixture(autouse=True)
def reset_settings():
    token = llm._settings.set(None)
    yield
    llm._settings.reset(token)


def test_gemini_routes_text_and_images(monkeypatch):
    import requests
    response = Mock(status_code=200)
    response.json.return_value = {"candidates": [{"content": {"parts": [{"text": '{"text":"product"}'}]}}]}
    factory = Mock(return_value=response)
    monkeypatch.setattr(requests, "post", factory)
    monkeypatch.setattr(llm, "_log", lambda record: None)
    llm.configure("gemini", "test-key", "test-model")
    assert llm.call_json("system", "read", "transcribe", images=["data:image/jpeg;base64,AAAA"]) == {"text": "product"}
    assert factory.call_args.args[0].endswith("/models/test-model:generateContent")
    assert factory.call_args.kwargs["headers"]["x-goog-api-key"] == "test-key"
    request = factory.call_args.kwargs["json"]
    assert request["contents"][0]["parts"][1]["inlineData"] == {"mimeType": "image/jpeg", "data": "AAAA"}


def test_missing_gemini_key_has_actionable_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    llm.configure("gemini", "", "test-model")
    with pytest.raises(ValueError, match="Enter your API key"):
        llm.call_json("system", "user", "check")


def test_mock_does_not_need_key():
    llm.configure("mock", "", "unused")
    assert llm.call_json("system", "user", "check") is None


def test_empty_key_in_app_falls_back_to_env_key(monkeypatch):
    import requests
    response = Mock(status_code=200)
    response.json.return_value = {"candidates": [{"content": {"parts": [{"text": '{"ok":true}'}]}}]}
    factory = Mock(return_value=response)
    monkeypatch.setattr(requests, "post", factory)
    monkeypatch.setattr(llm, "_log", lambda record: None)
    monkeypatch.setenv("GEMINI_API_KEY", "env-key")
    llm.configure("gemini", "", "test-model")
    assert llm.call_json("system", "user", "check") == {"ok": True}
    assert factory.call_args.kwargs["headers"]["x-goog-api-key"] == "env-key"


def test_empty_model_uses_default(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "env-model")
    llm.configure("gemini", "", "")
    assert llm.model_name() == "env-model"
