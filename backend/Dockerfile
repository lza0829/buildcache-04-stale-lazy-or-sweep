FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
ENV BUILDCACHE_DB=/data/buildcache.db
EXPOSE 13400
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "13400"]
