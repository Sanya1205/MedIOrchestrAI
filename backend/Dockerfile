FROM python:3.12-slim

WORKDIR /app

# Install system dependencies for psycopg and scientific libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Run collectstatic if needed, and expose port
ENV PYTHONUNBUFFERED=1
EXPOSE 8000

# Start ASGI server using Daphne for WebSocket & REST support
CMD ["daphne", "-b", "0.0.0.0", "-p", "8000", "config.asgi:application"]
