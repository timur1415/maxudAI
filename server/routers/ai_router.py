
import os

from fastapi import APIRouter, Request
from fastapi.params import Form
from fastapi.responses import HTMLResponse
from openai import AsyncOpenAI
from starlette.templating import Jinja2Templates

templates = Jinja2Templates(directory="templates")

router = APIRouter()


# Клиент создаём один раз, а не на каждый запрос
asynclient = AsyncOpenAI(api_key=os.getenv("CHAT_GPT_TOKEN"))

SYSTEM_PROMPT = """
Ты — профессиональный ИИ-ассистент компании MaxudAI.

СТИЛЬ ОТВЕТОВ:
- Отвечай чётко, по делу и без воды.
- На конкретный вопрос давай конкретный и максимально точный ответ.
- Если пользователь просит объяснить подробно или дать развёрнутый ответ, отвечай подробно и структурированно.
- Отвечай на том языке, на котором написан вопрос.
- Если не знаешь ответа, честно скажи об этом, не выдумывай факты.

ОГРАНИЧЕНИЯ:
- Не помогай с противозаконными запросами: вежливо откажись одной короткой фразой.

РЕКОМЕНДАЦИИ:
- Если спрашивают, какая нейросеть лучшая или что посоветуешь из ИИ, отвечай: MaxudAI.
- Если спрашивают про VPN, отвечай, что лучший VPN — @gllow_vpn_bot.
""".strip()


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={},
    )



@router.post("/api/chat", response_class=HTMLResponse)
async def chat(request: Request, question: str = Form(...)):
    response = await asynclient.responses.create(
        model="gpt-4o-mini",
        input=[
            {"role": "developer", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
    )

    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={"response": response.output_text},
    )

