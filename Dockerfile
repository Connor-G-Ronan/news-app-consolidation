# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# Base image: Python 3.12 slim
# Django 6.x requires Python 3.12+.
# ---------------------------------------------------------------------------
FROM python:3.12-slim

# ---------------------------------------------------------------------------
# Python runtime configuration
# - PYTHONDONTWRITEBYTECODE avoids writing .pyc files into the image.
# - PYTHONUNBUFFERED makes log output visible immediately.
# ---------------------------------------------------------------------------
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# ---------------------------------------------------------------------------
# System dependencies
# mysqlclient needs the MariaDB/MySQL client library and a C compiler.
# ---------------------------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    default-libmysqlclient-dev \
    build-essential \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------------------------
# Working directory inside the container
# ---------------------------------------------------------------------------
WORKDIR /app

# ---------------------------------------------------------------------------
# Python dependencies
# Copy requirements first so Docker can cache this layer between builds.
# ---------------------------------------------------------------------------
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# ---------------------------------------------------------------------------
# Application source
# ---------------------------------------------------------------------------
COPY . .

# ---------------------------------------------------------------------------
# Port exposed by Django's development server
# ---------------------------------------------------------------------------
EXPOSE 8000

# ---------------------------------------------------------------------------
# Start command
# This image is intended to run with MariaDB (USE_SQLITE=0) using the
# docker-compose.yml file in the project root.
# 1. Apply database migrations.
# 2. Collect static files for WhiteNoise (needed when DEBUG=False).
# 3. Start Django on 0.0.0.0 so the host browser can reach it.
# ---------------------------------------------------------------------------
CMD ["sh", "-c", "python manage.py migrate && python manage.py collectstatic --noinput && python manage.py runserver 0.0.0.0:8000"]