FROM python:3.9-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    cron \
    chromium \
    chromium-driver \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browsers
RUN pip install playwright && playwright install chromium

# Copy application code
COPY src/ ./src/
COPY config.yaml .

# Copy scheduler files
COPY scheduler/crontab /etc/cron.d/leadgen-cron
COPY scheduler/entrypoint.sh /entrypoint.sh

# Set permissions
RUN chmod 0644 /etc/cron.d/leadgen-cron \
    && chmod +x /entrypoint.sh \
    && crontab /etc/cron.d/leadgen-cron

# Create log file
RUN touch /var/log/cron.log

ENTRYPOINT ["/entrypoint.sh"]
