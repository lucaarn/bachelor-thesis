FROM python:3.14-slim

WORKDIR /app

COPY mqtt/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common /app/common
COPY mqtt /app/mqtt

ENV PYTHONPATH=/app

CMD if [ "$ROLE" = "publisher" ]; then \
        python mqtt/publisher.py; \
    else \
        python mqtt/subscriber.py; \
    fi