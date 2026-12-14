import base64
import logging
from pathlib import Path
from uuid import uuid4
import httpx
from fastapi import APIRouter, File, Request, UploadFile
from fastapi.params import Form
from starlette.templating import Jinja2Templates

from config.config import OPENAI_PHOTO_URL, OPENAI_TOKEN

templates = Jinja2Templates(directory="templates")
static_directory = Path("static")
static_directory.mkdir(parents=True, exist_ok=True)

router = APIRouter()
logger = logging.getLogger(__name__)
MAX_IMAGES = 4
MAX_IMAGE_MB = 10
MAX_TOTAL_IMAGE_MB = 20
MB = 1024 * 1024
IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}


def photo_page(request: Request, *, prompt: str = "", photo: str = "", error: str = ""):
    return templates.TemplateResponse(
        request=request,
        name="photo/photo.html",
        context={
            "request": request,
            "prompt": prompt,
            "photo": photo,
            "error": error,
            "max_images": MAX_IMAGES,
            "max_image_mb": MAX_IMAGE_MB,
            "max_total_image_mb": MAX_TOTAL_IMAGE_MB,
        },
    )


@router.get("/ai_photo")
async def ai_photo(request: Request):
    return photo_page(request)


@router.post("/create_ai_photo")
async def create_ai_photo(
    request: Request,
    prompt: str = Form(...),
    image: list[UploadFile] | None = File(None),
):
    payload = {
        "model": "black-forest-labs/flux-3-image-klein",
        "prompt": prompt,
        "response_format": "url",
    }

    uploads = [upload for upload in (image or []) if upload.filename]
    if len(uploads) > MAX_IMAGES:
        return photo_page(request, prompt=prompt, error=f"К одному сообщению можно приложить до {MAX_IMAGES} фото.")

    references = []
    remaining = MAX_TOTAL_IMAGE_MB * MB
    for upload in uploads:
        if upload.content_type not in IMAGE_TYPES:
            return photo_page(request, prompt=prompt, error="Выбери фото в формате JPG, PNG или WebP.")
        data = await upload.read(min(MAX_IMAGE_MB * MB, remaining) + 1)
        if not data:
            return photo_page(request, prompt=prompt, error="Одно из выбранных фото пустое.")
        if len(data) > remaining:
            return photo_page(request, prompt=prompt, error=f"Общий размер фото должен быть до {MAX_TOTAL_IMAGE_MB} МБ.")
        if len(data) > MAX_IMAGE_MB * MB:
            return photo_page(request, prompt=prompt, error=f"Размер одного фото должен быть до {MAX_IMAGE_MB} МБ.")
        remaining -= len(data)
        encoded = base64.b64encode(data).decode()
        references.append({
            "type": "image_url",
            "image_url": {"url": f"data:{upload.content_type};base64,{encoded}"},
        })
    if references:
        payload["input_references"] = references

    async with httpx.AsyncClient(timeout=120, follow_redirects=True) as client:
        try:
            response = await client.post(
                url=OPENAI_PHOTO_URL,
                headers={
                    "Authorization": f"Bearer {OPENAI_TOKEN}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            response.raise_for_status()
        except httpx.TimeoutException:
            logger.warning("Photo generation request timed out")
            return photo_page(
                request,
                prompt=prompt,
                error="Генерация заняла слишком много времени. Попробуй ещё раз.",
            )
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            logger.warning("Photo generation provider returned status %s", status)
            if status in {400, 403, 422}:
                error = (
                    "Такой запрос не удалось обработать. Нельзя генерировать изображения "
                    "реальных известных личностей. Измени описание и попробуй снова."
                )
            elif status == 429:
                error = "Слишком много запросов. Подожди немного и попробуй снова."
            else:
                error = "Сервис генерации временно недоступен. Попробуй повторить позже."
            return photo_page(request, prompt=prompt, error=error)
        except httpx.RequestError:
            logger.exception("Photo generation provider is unreachable")
            return photo_page(
                request,
                prompt=prompt,
                error="Не удалось связаться с сервисом генерации. Попробуй позже.",
            )

        try:
            result = response.json()
        except ValueError:
            logger.warning("Photo generation provider returned invalid JSON")
            return photo_page(
                request,
                prompt=prompt,
                error="Сервис вернул некорректный ответ. Попробуй ещё раз.",
            )

        images = result.get("data") if isinstance(result, dict) else None
        if not isinstance(images, list):
            logger.warning("Photo generation provider returned invalid image data")
            return photo_page(
                request,
                prompt=prompt,
                error="Сервис вернул некорректный ответ. Попробуй ещё раз.",
            )
        if not images:
            logger.warning("Photo generation provider returned no images")
            return photo_page(
                request,
                prompt=prompt,
                error="Изображение не создано. Уточни описание и попробуй снова.",
            )

        image = images[0]
        if not isinstance(image, dict):
            logger.warning("Photo generation provider returned an invalid image item")
            return photo_page(
                request,
                prompt=prompt,
                error="Сервис вернул некорректный ответ. Попробуй ещё раз.",
            )
        try:
            if image.get("url"):
                image_response = await client.get(image["url"])
                image_response.raise_for_status()
                image_bytes = image_response.content
            elif image.get("b64_json"):
                image_bytes = base64.b64decode(image["b64_json"], validate=True)
            else:
                raise ValueError("Image data is missing")
        except (httpx.HTTPError, ValueError):
            logger.exception("Failed to download generated image")
            return photo_page(
                request,
                prompt=prompt,
                error="Изображение создано, но не удалось его загрузить. Попробуй ещё раз.",
            )

        filename = f"ai-photo-{uuid4().hex}.png"
        (static_directory / filename).write_bytes(image_bytes)

        return photo_page(request, prompt=prompt, photo=f"/static/{filename}")

