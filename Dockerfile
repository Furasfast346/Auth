FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home app && mkdir -p /data && chown app:app /data
COPY app ./app
COPY static ./static
USER app
ENV PYTHONUNBUFFERED=1 DATABASE_URL=sqlite+aiosqlite:////data/app.db
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--port","8000"]
