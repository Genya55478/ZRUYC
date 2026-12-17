# ---------- Stage 1: build the React pages ----------
FROM node:22-slim AS frontend
WORKDIR /frontend

# Package lists first, so "npm ci" re-runs only when they change
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN npm run build
# result: /frontend/dist


# ---------- Stage 2: the Python server (this is what runs) ----------
FROM python:3.11-slim
WORKDIR /app

# Same trick: packages first, your code after
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY *.py ./
COPY --from=frontend /frontend/dist ./frontend/dist

ENV DATA_DIR=/data
EXPOSE 8000
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
