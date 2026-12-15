import logging

import httpx
from fastapi import APIRouter, Request, Response
from fastapi.params import Form
from fastapi.responses import HTMLResponse
from starlette.templating import Jinja2Templates

from config.config import OPENAI_TOKEN

templates = Jinja2Templates(directory="templates")

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/voice", response_class=HTMLResponse)
async def voice(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="voice.html",
        context={},
    )


@router.post("/voice")
async def voice_post(request: Request, voice_input: str = Form(...), voice: str = Form("")):
    async with httpx.AsyncClient(timeout=120) as client:
        response = await client.post(
            url="https://openrouter.ai/api/v1/audio/speech",
            headers={
                "Authorization": f"Bearer {OPENAI_TOKEN}",
                "Content-Type": "application/json",
                "HTTP-Referer": "<ai.maxud-coding.ru>", # Необязательно. URL сайта для рейтинга на OpenRouter.
                "X-OpenRouter-Title": "<maxudAI>", # Необязательно. Название сайта для рейтинга на OpenRouter.
            },
            json={
                "model": "fish-audio/s3-pro:free",
                "input": voice_input,
                "response_format": "mp3",
                "provider": {"only": ["fish-audio"]},
                **({"voice": voice.strip()} if voice.strip() else {}),
            },
        )
    response.raise_for_status()

    return Response(content=response.content, media_type="audio/mpeg") 