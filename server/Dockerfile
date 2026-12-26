FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000

WORKDIR /app

# Runtime libraries used by Pillow, OpenCV/Ultralytics, and TensorFlow.
RUN apt-get update \
    && apt-get install --no-install-recommends -y ca-certificates libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*

COPY server/requirements.txt /app/server/requirements.txt
RUN python -m pip install --upgrade pip \
    && grep -vE '^(torch|torchvision|ultralytics)(==|$)' /app/server/requirements.txt > /tmp/requirements-no-torch.txt \
    && python -m pip install filelock networkx jinja2 fsspec sympy \
    && python -m pip install --index-url https://download.pytorch.org/whl/cpu --no-deps torch==2.16.0 torchvision==0.29.2 \
    && python -m pip install opencv-python requests psutil pyyaml nvidia-ml-py \
    && python -m pip install --no-deps ultralytics-thop ultralytics-platform \
    && python -m pip install -r /tmp/requirements-no-torch.txt \
    && python -m pip install --no-deps ultralytics==8.4.254

COPY server /app/server

# Run as an unprivileged user. The storage directory remains writable for the
# local Compose profile; production S3 mode does not need local persistence.
RUN groupadd --system worthit \
    && useradd --system --gid worthit --home-dir /app --no-create-home worthit \
    && mkdir -p /app/server/storage \
    && chown -R worthit:worthit /app

USER worthit

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.getenv(\"PORT\", \"8000\")}/api/health', timeout=4)" || exit 1

# Cloud Run supplies PORT. Keep one worker because each worker loads both
# checkpoints and multiplies the memory footprint.
CMD ["sh", "-c", "exec python -m uvicorn server.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
