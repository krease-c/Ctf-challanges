FROM python:3.12-slim

RUN useradd -m -u 10004 ctf
WORKDIR /app

COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ /app/

ENV FLAG="flag{test_flag_set_FLAG_env_var}"

USER ctf
EXPOSE 8004
# IMPORTANT: one worker (in-memory state must be shared) + many threads so the
# check-then-act in /redeem can actually interleave. Do NOT raise -w above 1.
CMD ["gunicorn", "-b", "0.0.0.0:8004", "-w", "1", "--threads", "24", \
     "--worker-class", "gthread", "app:app"]
