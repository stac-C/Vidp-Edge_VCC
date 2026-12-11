FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src ./src
RUN useradd -r -u 10001 vidp && mkdir /data && chown vidp /data
USER vidp
ENV BUFFER_DB=/data/buffer.db CLIP_DIR=/data/clips
EXPOSE 9100
CMD ["python", "-m", "vidp_edge.main"]
