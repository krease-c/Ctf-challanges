# Build-only image: regenerates dist/vault.xlsx. Nothing is hosted for this challenge.
FROM python:3.12-slim
RUN pip install --no-cache-dir openpyxl
WORKDIR /chal
COPY src/ src/
CMD ["python3", "src/generate.py"]
