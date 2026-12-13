import os

from dotenv import load_dotenv

load_dotenv()

OPENAI_PHOTO_URL = os.getenv("OPEN_AI_BASE_URL_PHOTO")
OPENAI_TOKEN = os.getenv("OPEN_AI_TOKEN")
OPENAI_BASE_URL = os.getenv("OPEN_AI_BASE_URL")
TOKEN = os.getenv("TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")
TELEGRAM_WEBHOOK_PATH = os.getenv("TELEGRAM_WEBHOOK_PATH")
SECRET_TOKEN = os.getenv("SECRET_TOKEN")