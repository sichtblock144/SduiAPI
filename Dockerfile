FROM python:3.11-slim

WORKDIR /app

# Install runtime dependencies
COPY requirements-automation.txt ./
RUN pip install --no-cache-dir -r requirements-automation.txt

# Copy only the pieces we need for the automation CLI
COPY sdui_automation ./sdui_automation
COPY .env.example ./

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

# Expose the default output directory as a volume for convenience
VOLUME ["/output"]

CMD ["python", "-m", "sdui_automation"]
