FROM python:3.14-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y iproute2

COPY nats/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common /app/common
COPY nats /app/nats


ENV PYTHONPATH=/app

CMD if [ "$ROLE" = "publisher" ]; then \
        chmod +x common/network.sh; \
        ./common/network.sh; \
        python -u nats/publisher.py; \
    else \
        python -u nats/subscriber.py; \
    fi