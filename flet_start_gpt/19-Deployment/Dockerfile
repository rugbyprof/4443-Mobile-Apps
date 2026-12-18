FROM python:3.12-slim
WORKDIR /app
COPY requirements-server.txt .
RUN pip install --no-cache-dir -r requirements-server.txt     && useradd --uid 10001 --create-home app     && mkdir /data && chown app:app /data
COPY backend/ backend/
USER app
ENV LAB_DB_PATH=/data/server.sqlite3 PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
