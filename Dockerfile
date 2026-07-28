FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Shell form kullanılır (exec form değil) ki $PORT değişkeni genişletilebilsin
# -- Railway gibi platformlar container'a dinlenecek portu PORT ortam
# değişkeniyle bildirir; lokal/docker-compose'da PORT set edilmediğinde 8000'e
# düşer.
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
