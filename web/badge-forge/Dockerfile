FROM python:3.12-slim

RUN useradd -m -u 10003 ctf
WORKDIR /app

COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/

ENV FLAG="flag{test_flag_set_FLAG_env_var}"
ENV FLAG_PATH="/tmp/flag.txt"

USER ctf
EXPOSE 8003
CMD ["gunicorn", "-b", "0.0.0.0:8003", "-w", "2", "--threads", "4", "app:app"]
