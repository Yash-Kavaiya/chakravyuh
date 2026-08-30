# syntax=docker/dockerfile:1
FROM node:22-alpine AS console
WORKDIR /src/console-web
COPY console-web/package.json console-web/package-lock.json ./
RUN npm ci
COPY console-web/ ./
RUN npm run build

FROM python:3.12-slim AS wheels
WORKDIR /build
RUN pip install --no-cache-dir build
COPY pyproject.toml README.md uv.lock ./
COPY src ./src
RUN python -m build --wheel

FROM nginx:alpine AS console-static
COPY --from=console /src/console-web/dist /usr/share/nginx/html
COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 8080

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CHAKRA_ARTIFACTS_DIR=/app/artifacts CHAKRA_CONFIGS_DIR=/app/configs
COPY --from=wheels /build/dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl
COPY --from=console /src/console-web/dist /app/console-web/dist
COPY configs ./configs
COPY configs /usr/local/lib/python3.12/configs
COPY deploy/fixture-model /app/artifacts/models/fixture
EXPOSE 8080
CMD ["chakra", "serve", "--host", "0.0.0.0", "--port", "8080"]

