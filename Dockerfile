FROM python:3.12.8-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# End-to-end: invariant tests -> adversarial simulation (+ offline audit) -> benchmark
CMD ["sh", "-c", "python -m pytest tests -q && python scripts/simulate_100k.py --calls 20000 && python scripts/benchmark.py"]