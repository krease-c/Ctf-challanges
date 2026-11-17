FROM python:3.12-slim

# non-root runtime
RUN useradd -m -u 10001 ctf
WORKDIR /app

COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/

# Flag is injected at deploy time; this default is only for local testing.
ENV FLAG="flag{test_flag_set_FLAG_env_var}"
ENV SECRET_KEY="change-me-at-deploy"

USER ctf
EXPOSE 8001
# 2 workers is plenty for a CTF; threads help with concurrent players.
CMD ["gunicorn", "-b", "0.0.0.0:8001", "-w", "2", "--threads", "4", "app:app"]
