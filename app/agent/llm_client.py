
import asyncio
import httpx

from app.core.config import settings


class GroqClient:
    def __init__(self):
        if not settings.XAI_API_KEY:
            raise ValueError("Groq API key is not configured.")

        self.api_key = settings.XAI_API_KEY
        self.model = settings.XAI_MODEL
        self.base_url = "https://api.groq.com/openai/v1/chat/completions"
        self.last_usage = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0
        }
        self.last_finish_reason = None

        self.total_usage = {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0
        }

    async def chat_completion(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        temperature: float = 0.2
    ) -> dict:

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_completion_tokens": 512
        }

        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"

        async with httpx.AsyncClient(timeout=60) as client:

            for attempt in range(3):
                response = await client.post(
                    self.base_url,
                    headers=headers,
                    json=payload
                )

                if response.status_code == 429:
                    if attempt == 2:
                        print("[GROQ] Rate limit retries exhausted.")
                        print("[GROQ] Error details:", response.text[:2000])
                        response.raise_for_status()

                    retry_after = response.headers.get("Retry-After")

                    try:
                        delay = (
                            float(retry_after)
                            if retry_after
                            else 2 ** (attempt + 1)
                        )
                    except ValueError:
                        delay = 2 ** (attempt + 1)

                    delay = min(delay, 30)

                    print(
                        f"[GROQ] Rate limited. Retrying in "
                        f"{delay} seconds (attempt {attempt + 1}/3)."
                    )

                    await asyncio.sleep(delay)
                    continue

                if response.status_code >= 400:
                    print("[GROQ] HTTP status:", response.status_code)
                    print("[GROQ] Response size:", len(response.content))
                    print("[GROQ] Error details:", response.text[:2000])

                response.raise_for_status()

                data = response.json()

                choice = data["choices"][0]
                message = choice["message"]
                self.last_finish_reason = choice.get("finish_reason")

                print(
                    f"[GROQ] Finish reason: {self.last_finish_reason}"
                )

                usage = data.get("usage", {})

                self.last_usage = {
                    "prompt_tokens": usage.get("prompt_tokens", 0),
                    "completion_tokens": usage.get("completion_tokens", 0),
                    "total_tokens": usage.get("total_tokens", 0)
                }

                for key in self.total_usage:
                    self.total_usage[key] += self.last_usage[key]

                print("[GROQ USAGE]", self.last_usage)
                return message
        raise RuntimeError("Groq request failed after retries.")

    async def generate_response(
        self,
        messages: list[dict],
        temperature: float = 0.2
    ) -> str:

        result = await self.chat_completion(
            messages=messages,
            temperature=temperature
        )

        return result.get("content") or ""


groq_client = GroqClient()
