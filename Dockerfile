FROM python:3.11-slim

WORKDIR /app

# Environment variables
ENV PYTHONUNBUFFERED=1 \
    TIMEZONE=Asia/Kolkata

# Copy requirements first (layer caching)
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd non-root-usr-group && useradd -g non-root-usr-group -m usr-one

COPY --chown=usr-one:non-root-usr-group . .

USER usr-one

# Expose port
EXPOSE 8000

# Run FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
