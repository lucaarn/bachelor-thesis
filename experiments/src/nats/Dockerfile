FROM python:3.14-slim

WORKDIR /app

RUN pip install --no-cache-dir nats-py==2.12.0

COPY common /app/common
COPY nats /app/nats


ENV PYTHONPATH=/app

CMD if [ "$ROLE" = "publisher" ]; then \
        python -u nats/publisher.py; \
    else \
        python -u nats/subscriber.py; \
    fi