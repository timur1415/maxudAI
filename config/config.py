import os

from dotenv import load_dotenv

load_dotenv()


CHAT_GPT_TOKEN = os.getenv("CHAT_GPT_TOKEN")
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
TELEGRAM_WEBHOOK_PATH = os.getenv("TELEGRAM_WEBHOOK_PATH")
SECRET_TOKEN = os.getenv("SECRET_TOKEN")