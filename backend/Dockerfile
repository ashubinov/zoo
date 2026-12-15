FROM node:20-alpine AS client
WORKDIR /client
COPY frontend/package*.json ./
RUN npm ci --no-audit
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim AS server
WORKDIR /app
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
FROM server
COPY backend/ backend/
COPY tests/ tests/
COPY --from=client /client/dist frontend/dist
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0"]
