from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from telegram import Update

from bot_init import create_aplication
from config.config import SECRET_TOKEN, TELEGRAM_WEBHOOK_PATH, WEBHOOK_URL
from server.routers.ai_photo_router import router as ai_photo_router
from server.routers.ai_router import router as ai_router
from server.routers.ai_voice_router import router as ai_voice_router
from server.routers.telegram_router import router as telegram_router
from server.routers.transcription_router import router as transcription_router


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

    app.mount("/static", StaticFiles(directory="static"), name="static")
    app.include_router(ai_router)
    app.include_router(ai_photo_router)
    app.include_router(ai_voice_router)
    app.include_router(transcription_router)
    app.include_router(telegram_router)

    return app

