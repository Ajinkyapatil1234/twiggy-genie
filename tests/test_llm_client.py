import asyncio

from app.agent.llm_client import groq_client


def test_chat_completion_sends_max_completion_tokens(monkeypatch):
    import httpx

    captured = {}

    class FakeResponse:
        status_code = 200
        content = b"{}"
        headers = {}

        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {"role": "assistant", "content": "Hello"},
                        "finish_reason": "stop"
                    }
                ],
                "usage": {
                    "prompt_tokens": 10,
                    "completion_tokens": 5,
                    "total_tokens": 15
                }
            }

    class FakeAsyncClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, headers, json):
            captured.update(json)
            return FakeResponse()

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    result = asyncio.run(
        groq_client.chat_completion(
            messages=[{"role": "user", "content": "Hello"}]
        )
    )

    assert result["content"] == "Hello"
    assert captured["max_completion_tokens"] == 512
    assert groq_client.last_finish_reason == "stop"


def test_chat_completion_captures_length_finish_reason(monkeypatch):
    import httpx

    class FakeResponse:
        status_code = 200
        content = b"{}"
        headers = {}

        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": "Incomplete response"
                        },
                        "finish_reason": "length"
                    }
                ],
                "usage": {
                    "prompt_tokens": 100,
                    "completion_tokens": 512,
                    "total_tokens": 612
                }
            }

    class FakeAsyncClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, url, headers, json):
            return FakeResponse()

    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    result = asyncio.run(
        groq_client.chat_completion(
            messages=[{"role": "user", "content": "Compare two menus"}]
        )
    )

    assert result["content"] == "Incomplete response"
    assert groq_client.last_finish_reason == "length"
