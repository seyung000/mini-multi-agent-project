FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY backend /app/backend
COPY data_pipeline /app/data_pipeline
COPY data /app/data

WORKDIR /app/backend/django
