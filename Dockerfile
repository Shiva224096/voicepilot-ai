# VoicePilot AI – one container (UI + API on a single HTTPS URL).
# Works unchanged on Hugging Face Spaces (port 7860), Render and Google Cloud Run (they set $PORT).
FROM node:20-alpine AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=7860 \
    PUBLIC_DEMO=true \
    FRONTEND_DIST=/app/frontend/dist REPORTS_DIR=/tmp/reports DATABASE_URL=sqlite:////tmp/voicepilot.db
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=web /web/dist /app/frontend/dist
# Run as a non-root user (Hugging Face Spaces requires uid 1000).
RUN useradd -m -u 1000 app && chown -R app /app
USER app
EXPOSE 7860
CMD exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips="*"
