FROM python:3.14-slim

WORKDIR /app

RUN pip install --no-cache-dir aiomqtt==2.4.0

COPY common /app/common
COPY mqtt /app/mqtt


ENV PYTHONPATH=/app

CMD if [ "$ROLE" = "publisher" ]; then \
        python -u mqtt/publisher.py; \
    else \
        python -u mqtt/subscriber.py; \
    fi