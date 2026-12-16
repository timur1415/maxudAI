

from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    Update,
    WebAppInfo,
)
from telegram.ext import (
    ContextTypes,
)

from config.config import WEBHOOK_URL


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = WEBHOOK_URL + "/"
    keyboard = [[InlineKeyboardButton("maxudAI miniapp", web_app=WebAppInfo(url=url))],[InlineKeyboardButton("maxudAI Website", url=url)], [InlineKeyboardButton("Генерация фото", web_app=WebAppInfo(url=WEBHOOK_URL + "/ai_photo"))], [InlineKeyboardButton("Генерация голоса", web_app=WebAppInfo(url=WEBHOOK_URL+ "/voice"))]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Hello! Welcome to maxudAI.",
        reply_markup=reply_markup
    )
    
