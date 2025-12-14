# Dockerfile para WeatherAgent
FROM python:3.12-slim-bookworm
WORKDIR /app
COPY . /app
# .venv está ignorado por .dockerignore y no se copiará al contenedor

RUN apt-get update && \
    apt-get upgrade -y && \
    apt-get install -y --no-install-recommends build-essential curl && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*


RUN pip install --upgrade pip && pip install uv
RUN uv pip install --system -r requirements.uv
EXPOSE 8080
CMD ["python", "main.py"]
