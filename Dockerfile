FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir mistralai mistralai-workflows
COPY apps/worker ./apps/worker
CMD ["python", "-m", "apps.worker.main"]