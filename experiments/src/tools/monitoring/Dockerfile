FROM python:3.14-slim

WORKDIR /app

RUN pip install --no-cache-dir docker==7.1.0

COPY common /app/common
COPY tools/monitoring/monitoring.py .

CMD ["python", "-u", "monitoring.py"]