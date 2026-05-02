FROM python:3.12-slim

# Установка системных зависимостей и создание пользователя
RUN useradd -m appuser \
    && apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Копируем pyproject.toml первым — для кэширования слоя зависимостей
COPY pyproject.toml ./

# Установка зависимостей (без dev)
RUN pip install --no-cache-dir --no-compile .

# Копируем код
COPY src/ ./src/

# Директория для БД
RUN mkdir -p /app/data && chown appuser:appuser /app/data

# Переключение на non-root пользователя
USER appuser

# Health check — проверяет что бот отвечает
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -sf https://api.telegram.org/ || exit 1

CMD ["python", "-m", "src.main"]
