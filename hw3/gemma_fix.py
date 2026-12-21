"""Gemma on Token Factory rejects more than one system message ("roles must alternate").
pydantic-ai sends the judge instructions and the PromptedOutput schema as separate system
messages, so this transport merges every system message into a single one before sending."""

import json
import os

import httpx
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider


class MergeSystemTransport(httpx.AsyncHTTPTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/chat/completions"):
            body = json.loads(request.content)
            msgs = body.get("messages", [])
            system = [m for m in msgs if m["role"] in ("system", "developer")]
            if len(system) > 1:
                text = "\n\n".join(
                    m["content"] if isinstance(m["content"], str)
                    else " ".join(p.get("text", "") for p in m["content"])
                    for m in system
                )
                rest = [m for m in msgs if m["role"] not in ("system", "developer")]
                body["messages"] = [{"role": "system", "content": text}, *rest]
                content = json.dumps(body).encode()
                headers = dict(request.headers)
                headers["content-length"] = str(len(content))
                request = httpx.Request(request.method, request.url, headers=headers,
                                        content=content, extensions=request.extensions)
        return await super().handle_async_request(request)


def judge_model(model_name: str = "google/gemma-3-27b-it"):
    return OpenAIChatModel(
        model_name=model_name,
        provider=OpenAIProvider(
            base_url="https://api.tokenfactory.nebius.com/v1/",
            api_key=os.environ["NEBIUS_API_KEY"],
            http_client=httpx.AsyncClient(transport=MergeSystemTransport(), timeout=120),
        ),
    )
