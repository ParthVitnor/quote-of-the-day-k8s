# Stage 1: Builder - Install dependencies
FROM python:3.12-slim AS builder

WORKDIR /code

# Create a virtual environment and add it to PATH
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --default-timeout=100 --no-cache-dir -r requirements.txt


# Stage 2: Runtime - Final lightweight image
FROM python:3.12-slim

WORKDIR /code

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TIMEZONE=Asia/Kolkata \
    PATH="/opt/venv/bin:$PATH"

# Copy installed dependencies from builder stage
COPY --from=builder /opt/venv /opt/venv

# Create non-root user and set ownership
RUN groupadd non-root-usr-group && useradd -g non-root-usr-group -m usr-one 

COPY --chown=usr-one:non-root-usr-group . .

# Switch to non-root user
USER usr-one

# Expose port
EXPOSE 8000

# Run FastAPI
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
