# Build-only image: regenerates dist/phone_extract.zip. Nothing is hosted for this challenge.
FROM python:3.12-slim
RUN pip install --no-cache-dir pyzipper
WORKDIR /chal
COPY src/ src/
CMD ["python3", "src/generate.py"]
