FROM python:3.14-slim

WORKDIR /app

RUN pip install --no-cache-dir docker==7.1.0

COPY common /app/common
COPY tools/stats/stats.py .

CMD ["python", "-u", "stats.py"]