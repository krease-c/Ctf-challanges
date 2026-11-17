FROM python:3.12-slim

RUN useradd -m -u 10005 ctf
WORKDIR /app

COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/

ENV FLAG="flag{test_flag_set_FLAG_env_var}"

USER ctf
EXPOSE 8005
# data is static/read-only, so multiple workers are fine here
CMD ["gunicorn", "-b", "0.0.0.0:8005", "-w", "2", "--threads", "4", "app:app"]
