FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FLASK_APP=app:create_app
WORKDIR /srv
COPY requirements.txt .
RUN pip install --only-binary=:all: --no-cache-dir -r requirements.txt && useradd -r -u 10001 visor && install -d -o visor /var/lib/visor
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 && rm -rf /var/lib/apt/lists/*
COPY . .
USER visor
EXPOSE 8000
CMD ["sh", "/srv/arranque.sh"]


