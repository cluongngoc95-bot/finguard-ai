FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Hugging Face Spaces runs containers as non-root UID 1000
RUN useradd -m -u 1000 user

WORKDIR /app
RUN chown -R user:user /app

USER user
ENV HOME=/home/user \
    PATH="/home/user/.local/bin:${PATH}"

COPY --chown=user:user requirements.txt ./
RUN python -m pip install --user --no-cache-dir -r requirements.txt

COPY --chown=user:user . .

# Pre-generate sample Excel file with UID 1000 write permissions & smoke-test backend imports
RUN mkdir -p /app/data && \
    python -c "from backend.services import ensure_sample_excel_on_disk; ensure_sample_excel_on_disk()"

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl --fail http://localhost:7860/_stcore/health || exit 1

CMD ["python", "-m", "streamlit", "run", "app.py", \
     "--server.port=7860", \
     "--server.address=0.0.0.0", \
     "--server.headless=true", \
     "--server.enableCORS=false", \
     "--server.enableXsrfProtection=false", \
     "--browser.gatherUsageStats=false"]
