import json
from io import BytesIO
from urllib.error import HTTPError

import pytest

import chat_openrouter as chat


def test_stream_unicode(monkeypatch):
    event = {"choices": [{"delta": {"content": "História 📖"}}]}
    data = f"data: {json.dumps(event, ensure_ascii=False)}\n\ndata: [DONE]\n"
    monkeypatch.setattr(chat.urllib.request, "urlopen", lambda *a, **kw: BytesIO(data.encode()))
    assert chat.stream_chat("fake", "openrouter/free", []) == "História 📖"


@pytest.mark.parametrize("code", [402, 429])
def test_retry_uses_free_router_even_with_paid_default(monkeypatch, code):
    models = []

    def reject(request, timeout):
        models.append(json.loads(request.data)["model"])
        raise HTTPError(request.full_url, code, "quota", {}, BytesIO(b"{}"))

    monkeypatch.setattr(chat, "DEFAULT_MODEL", "paid/model")
    monkeypatch.setattr(chat.urllib.request, "urlopen", reject)
    with pytest.raises(chat.BillingError):
        chat.stream_chat("fake", "other:free", [])
    assert models == ["other:free", "openrouter/free"]
