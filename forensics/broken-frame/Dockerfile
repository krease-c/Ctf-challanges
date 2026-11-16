# Build-only image: regenerates dist/snapshot.dat. Nothing is hosted for this challenge.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir pillow pyzipper
WORKDIR /chal
COPY src/ src/
CMD ["python3", "src/generate.py"]
