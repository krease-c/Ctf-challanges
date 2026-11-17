FROM python:3.12-slim
RUN useradd -m -u 10006 ctf
WORKDIR /app
COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ /app/
ENV FLAG="flag{test_flag_set_FLAG_env_var}"
USER ctf
EXPOSE 8006
# in-memory mutable state (passwords/tokens) -> exactly ONE worker
CMD ["gunicorn", "-b", "0.0.0.0:8006", "-w", "1", "--threads", "8", "app:app"]
