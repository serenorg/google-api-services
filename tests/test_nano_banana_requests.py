# ABOUTME: Checks what the nano-banana service asks Google for: the model, the shape and the resolution.
# ABOUTME: Answers every request locally, so no picture is drawn or paid for.

import asyncio
import base64
import importlib.util
import json
from pathlib import Path

import httpx
import pytest

SERVICE_DIR = Path(__file__).resolve().parents[1] / "nano-banana"
PICTURE = base64.b64encode(b"picture").decode("ascii")


@pytest.fixture
def client_and_requests(monkeypatch):
    spec = importlib.util.spec_from_file_location("nano_banana_client", SERVICE_DIR / "client.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    sent = []

    def answer(request: httpx.Request) -> httpx.Response:
        sent.append((request.url.path, json.loads(request.content)))
        part = {"inlineData": {"mimeType": "image/png", "data": PICTURE}}
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [part]}}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        module.httpx, "AsyncClient", lambda: real_client(transport=httpx.MockTransport(answer))
    )
    return module.GeminiImageClient(api_key="test-only"), sent


@pytest.mark.parametrize(("resolution", "image_size"), [("1k", "1K"), ("2k", "2K"), ("4k", "4K")])
def test_a_generated_picture_is_asked_for_at_the_requested_resolution(client_and_requests, resolution, image_size):
    client, sent = client_and_requests

    result = asyncio.run(client.generate("a reaction wheel", aspect_ratio="2:3", resolution=resolution))

    path, body = sent[0]
    assert path.endswith("/models/gemini-nano-banana-3:generateContent")
    assert body["generationConfig"]["imageConfig"] == {"aspectRatio": "2:3", "imageSize": image_size}
    assert result["images"] == [{"data": PICTURE, "mime_type": "image/png"}]


def test_an_edited_picture_keeps_the_shape_of_the_picture_sent(client_and_requests):
    client, sent = client_and_requests

    asyncio.run(client.edit(PICTURE, "change the outfit"))

    assert "imageConfig" not in sent[0][1]["generationConfig"]
