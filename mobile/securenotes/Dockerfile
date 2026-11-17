# Build-only image: regenerates dist/securenotes_challenge.zip from the committed,
# prebuilt APK (src/prebuilt/SecureNotes.apk). To rebuild the APK from source
# instead, see src/build_apk.sh and the writeup. Nothing is hosted for this challenge.
FROM python:3.12-slim
RUN pip install --no-cache-dir pycryptodome
WORKDIR /chal
COPY src/ src/
CMD ["python3", "src/generate.py"]
