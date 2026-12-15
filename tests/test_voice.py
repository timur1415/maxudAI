import asyncio
import unittest
from html.parser import HTMLParser
from unittest.mock import Mock, patch

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from server.routers.ai_voice_router import router, voice_post


app = FastAPI()
app.include_router(router)
client = TestClient(app)


class VoiceOptionsParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_voice_select = False
        self.options = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "select" and attrs.get("name") == "voice":
            self.in_voice_select = True
        elif tag == "option" and self.in_voice_select:
            self.options.append(attrs.get("value"))

    def handle_endtag(self, tag):
        if tag == "select":
            self.in_voice_select = False


class VoiceSelectionTests(unittest.TestCase):
    @patch("server.routers.ai_voice_router.httpx.AsyncClient")
    def test_available_voices_can_be_submitted(self, client_class):
        post = client_class.return_value.__aenter__.return_value.post
        post.return_value = Mock(content=b"audio")
        page = client.get("/voice")
        self.assertEqual(page.status_code, 200)
        parser = VoiceOptionsParser()
        parser.feed(page.text)
        voices = [voice for voice in parser.options if voice]
        self.assertGreaterEqual(len(set(voices)), 4)
        for voice in voices:
            with self.subTest(voice=voice):
                response = client.post(
                    "/voice", data={"voice_input": "Привет", "voice": voice}
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(post.call_args.kwargs["json"]["voice"], voice)

    @patch("server.routers.ai_voice_router.httpx.AsyncClient")
    def test_selected_voice_is_forwarded(self, client_class):
        post = client_class.return_value.__aenter__.return_value.post
        post.return_value = Mock(content=b"audio")
        response = client.post(
            "/voice", data={"voice_input": "Привет", "voice": "  voice-id  "}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(post.call_args.kwargs["json"]["voice"], "voice-id")

    @patch("server.routers.ai_voice_router.httpx.AsyncClient")
    def test_default_voice_is_omitted(self, client_class):
        post = client_class.return_value.__aenter__.return_value.post
        post.return_value = Mock(content=b"audio")
        for voice in (None, "", "  "):
            with self.subTest(voice=voice):
                data = {"voice_input": "Привет"}
                if voice is not None:
                    data["voice"] = voice
                response = client.post("/voice", data=data)

                self.assertEqual(response.status_code, 200)
                self.assertNotIn("voice", post.call_args.kwargs["json"])


class VoiceConcurrencyTests(unittest.IsolatedAsyncioTestCase):
    async def test_requests_can_run_concurrently(self):
        started = 0
        both_started = asyncio.Event()

        async def post(**kwargs):
            nonlocal started
            started += 1
            if started == 2:
                both_started.set()
            await asyncio.wait_for(both_started.wait(), timeout=2)
            return Mock(content=b"audio")

        request = Request({"type": "http"})
        with patch("server.routers.ai_voice_router.httpx.AsyncClient") as client_class:
            client_class.return_value.__aenter__.return_value.post.side_effect = post
            responses = await asyncio.gather(
                voice_post(request, "Первый", ""),
                voice_post(request, "Второй", ""),
            )

        self.assertEqual([response.body for response in responses], [b"audio", b"audio"])
