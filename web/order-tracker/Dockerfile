FROM python:3.12-slim

RUN useradd -m -u 10002 ctf
WORKDIR /app

COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/

# Flag injected at deploy; default is only for local testing.
ENV FLAG="flag{test_flag_set_FLAG_env_var}"
ENV DB_PATH="/tmp/tracker.db"

USER ctf
EXPOSE 8002
CMD ["gunicorn", "-b", "0.0.0.0:8002", "-w", "2", "--threads", "8", "app:app"]
