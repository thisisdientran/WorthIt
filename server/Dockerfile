FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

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

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "8000"]
