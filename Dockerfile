# One image that runs the whole of Remember: the API and the built site.
#
#   docker build -t remember .
#   docker run -p 8001:8001 -v remember-data:/data -e OPENAI_API_KEY=... remember
#
# Then open http://localhost:8001. All data is in the /data volume.

FROM node:20-slim AS site
WORKDIR /site
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 DATABASE_PATH=/data/remember.db
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=site /site/build /app/frontend/build
RUN mkdir -p /data
VOLUME /data
EXPOSE 8001
# Hosts such as Render tell the container which port to use through $PORT.
CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port ${PORT:-8001}"]
