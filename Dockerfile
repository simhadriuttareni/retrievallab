FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml ./
RUN pip install --no-cache-dir -e .

COPY src ./src
COPY evals ./evals
COPY scripts ./scripts

EXPOSE 8000
CMD ["uvicorn", "retrievallab.main:app", "--host", "0.0.0.0", "--port", "8000"]