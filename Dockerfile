FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py index.html ./
COPY api ./api

EXPOSE 9878

CMD ["gunicorn", "--bind", "0.0.0.0:9878", "--workers", "2", "--threads", "4", "--timeout", "120", "app:app"]
