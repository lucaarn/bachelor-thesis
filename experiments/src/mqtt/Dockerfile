FROM python:3.14-slim

WORKDIR /app

RUN apt-get update && \
    apt-get install -y iproute2 && \
    rm -rf /var/lib/apt/lists/*

COPY mqtt/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common /app/common
COPY mqtt /app/mqtt


ENV PYTHONPATH=/app

CMD if [ "$ROLE" = "publisher" ]; then \
        chmod +x common/network.sh; \
        ./common/network.sh; \
        python -u mqtt/publisher.py; \
    else \
        python -u mqtt/subscriber.py; \
    fi