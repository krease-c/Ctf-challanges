# Build-only image: regenerates dist/skyline-weather.zip. Nothing is hosted for this challenge.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /chal
COPY src/ src/
CMD ["python3", "src/generate.py"]
