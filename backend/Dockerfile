FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# ONNX Runtime membutuhkan libgomp (OpenMP) di image slim.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY . .

RUN chmod +x entrypoint.sh \
    && groupadd --system atsa \
    && useradd --system --gid atsa --create-home atsa \
    && chown -R atsa:atsa /app

USER atsa

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
