# Build-only image: regenerates dist/chatapp_extract.zip. Nothing is hosted for this challenge.
FROM python:3.12-slim
WORKDIR /chal
COPY src/ src/
CMD ["python3", "src/generate.py"]
