FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir "mistralai>=3.0" "mistralai-workflows" "opentelemetry-sdk<1.46"
COPY apps/worker ./apps/worker
CMD ["python", "apps/worker/main.py"]
