FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py db.py agent.py fetch_texts.py schema.sql schema_pg.sql books_seed.json ./
RUN mkdir -p /app/texts /data
ENV ATRIUM_DB=/data/atrium.db
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
