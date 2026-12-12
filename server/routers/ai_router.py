import logging
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.params import Form
from fastapi.responses import HTMLResponse
from openai import AsyncOpenAI
from pydantic import BaseModel, TypeAdapter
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
    previous = history_adapter.validate_json(history)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    # Добавляем предыдущие сообщения в историю, ограничивая их HISTORY_LIMIT
    for message in previous[-HISTORY_LIMIT:]:
        print(message)
        messages.append(message.model_dump())

    messages.append({
        "role": "user",
        "content": question,
    })

    async with AsyncOpenAI(
    base_url=OPENAI_BASE_URL,
    api_key=OPENAI_TOKEN,
    ) as client:
        response = await client.chat.completions.create(
            model="deepseek/deepseek-v4.1-flash-1017",
            messages=messages,
            extra_body={"reasoning": {"enabled": True}},
        )


    assistant_message = response.choices[0].message

    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={"response": assistant_message.content},
    )