FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY publisher.py .
COPY subscriber.py .

CMD if [ "$ROLE" = "publisher" ]; then \
        python publisher.py; \
    else \
        python subscriber.py; \
    fi