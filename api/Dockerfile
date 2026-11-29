FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_ROOT_USER_ACTION=ignore \
    YOLO_CONFIG_DIR=/tmp/Ultralytics \
    MPLCONFIGDIR=/tmp/matplotlib

WORKDIR /app

# Dependencias del sistema para OpenCV/FFmpeg sin entorno gráfico
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libglib2.0-0 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Crear usuario no-root y directorios antes de copiar archivos (evita chown -R lento en Podman rootless)
RUN useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /data/videos /app/weights /tmp/Ultralytics /tmp/matplotlib && \
    chown -R appuser:appuser /app /data /tmp/Ultralytics /tmp/matplotlib

# Instalar PyTorch CPU por defecto (~200MB en vez de ~6GB de librerías nvidia-cuda)
ARG TORCH_INDEX_URL=https://download.pytorch.org/whl/cpu
COPY --chown=appuser:appuser requirements.txt .
RUN pip install --upgrade pip && \
    pip install torch torchvision --index-url ${TORCH_INDEX_URL} && \
    pip install -r requirements.txt

COPY --chown=appuser:appuser . .

USER appuser

EXPOSE 8000

CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8000"]
