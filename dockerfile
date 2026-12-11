FROM python:3.12-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

ENV WHISPER_MODEL=/opt/whisper/base HF_HUB_DISABLE_XET=1
RUN python -c "from faster_whisper.utils import download_model; download_model('base', output_dir='/opt/whisper/base')"

COPY . .

CMD ["python", "main.py"]