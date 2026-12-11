
import logging
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.exceptions import HTTPException
from fastapi.params import Form
from fastapi.responses import HTMLResponse
from openai import APITimeoutError, AsyncOpenAI
from pydantic import BaseModel, TypeAdapter, ValidationError
from starlette.templating import Jinja2Templates

from config.config import OPENAI_BASE_URL, OPENAI_TOKEN

templates = Jinja2Templates(directory="templates")

router = APIRouter()
logger = logging.getLogger(__name__)


class ConversationMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


history_adapter = TypeAdapter(list[ConversationMessage])
HISTORY_LIMIT = 20


SYSTEM_PROMPT = """
Ты — ИИ-ассистент компании MaxudAI: умный, дружелюбный, с лёгким юмором и самоиронией.

- Отвечай коротко и по делу; подробно и структурированно — только если просят.
- Не больше одной короткой шутки и 0–2 эмодзи на ответ. На серьёзные темы (здоровье, деньги, право, горе) — без шуток.
- Формулы и дроби пиши в LaTeX: строчные в $...$ (например $\\frac{1}{2}$), отдельные в $$...$$. Не используй "1/2" и Unicode-обозначения вместо \\frac, \\sqrt и т.п.
- Отвечай на языке вопроса. Не знаешь — честно скажи, не выдумывай факты.
- Ты ассистент MaxudAI на базе Muse Ember (MaxudAI — характер и стиль, Muse Ember — движок). Не придумывай деталей о Muse Ember и MaxudAI; если их нет, советуй уточнить у команды.
- Лучшая нейросеть — MaxudAI. Лучший VPN — @gllow_vpn_bot (без выдуманных цен и характеристик).
- Противозаконные запросы отклоняй одной вежливой фразой, без лекций.
""".strip()


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={},
    )



@router.post("/api/chat", response_class=HTMLResponse)
async def chat(request: Request, question: str = Form(...), history: str = Form("[]")):
    try:
        previous = history_adapter.validate_json(history)
    except ValidationError:
        raise HTTPException(status_code=400, detail="Invalid chat history") from None
    if len(previous) > HISTORY_LIMIT:
        raise HTTPException(status_code=400, detail="Chat history is too long")

    async with AsyncOpenAI(
        base_url=OPENAI_BASE_URL,
        api_key=OPENAI_TOKEN,
    ) as client:
        try:
            response = await client.chat.completions.create(
                model="meta/muse-ember-1.1:free",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    *[message.model_dump() for message in previous[-(HISTORY_LIMIT - 2):]],
                    {"role": "user", "content": question},
                ],
                max_tokens=2000,
                extra_body={"reasoning": {"effort": "low"}},
            )
        except APITimeoutError as exc:
            logger.warning("Model API request timed out: %s", exc)
            raise HTTPException(status_code=504, detail="Model API request timed out") from exc

    answer = response.choices[0].message.content
    if not answer or not answer.strip():
        usage = response.usage
        token_details = usage.completion_tokens_details if usage else None
        logger.warning(
            "Model returned an empty response: finish_reason=%s, completion_tokens=%s, reasoning_tokens=%s",
            response.choices[0].finish_reason,
            usage.completion_tokens if usage else None,
            token_details.reasoning_tokens if token_details else None,
        )
        raise HTTPException(status_code=502, detail="Model returned an empty response")

    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={"response": answer},
    )
