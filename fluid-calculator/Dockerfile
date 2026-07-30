# Stage 1: установка зависимостей
FROM python:3.12-alpine AS builder

WORKDIR /build

COPY app/requirements.txt .

# Устанавливаем зависимости в отдельную директорию
# --no-compile: не создаём .pyc файлы (экономия места)
# --no-cache-dir: не сохраняем кэш pip
RUN pip install --no-cache-dir --no-compile --prefix=/install -r requirements.txt

# Stage 2: финальный образ
FROM python:3.12-alpine

WORKDIR /app

# Копируем только установленные пакеты из builder
COPY --from=builder /install /usr/local

# Копируем код приложения
COPY app/ .

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "potok:app"]