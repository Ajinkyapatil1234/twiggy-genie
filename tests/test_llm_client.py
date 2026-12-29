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
                    {"message": {"role": "assistant", "content": "Hello"}}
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
