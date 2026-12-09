from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from telegram import Update

from bot_init import create_aplication
from config.config import SECRET_TOKEN, TELEGRAM_WEBHOOK_PATH, WEBHOOK_URL
from server.routers.telegram_router import router as telegram_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # await init_db()
    application = await create_aplication()

    app.state.bot_app = application

    await application.initialize()
    await application.start()
    await application.bot.set_webhook(
        url=WEBHOOK_URL + TELEGRAM_WEBHOOK_PATH,
        allowed_updates=Update.ALL_TYPES,
        drop_pending_updates=True,
        secret_token=SECRET_TOKEN,
    )

    yield
    # что будет происходить при выходе
    try:
        await application.bot.delete_webhook()
    finally:
        await application.stop()
        await application.shutdown()



def init_fastapi_app():
    app = FastAPI(lifespan=lifespan)

    @app.get("/", response_class=FileResponse)
    async def index():
        return FileResponse(Path(__file__).resolve().parent.parent / "templates" / "index.html")

    app.include_router(telegram_router)

    return app

