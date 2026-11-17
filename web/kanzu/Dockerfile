FROM node:20-slim
RUN useradd -m -u 10007 ctf
WORKDIR /app
COPY src/package.json src/package-lock.json* ./
RUN npm install --omit=dev
COPY src/server.js ./
ENV FLAG="flag{test_flag_set_FLAG_env_var}"
ENV PORT=8007
USER ctf
EXPOSE 8007
# single Node process on purpose: the pollution is in-process global state,
# so do NOT run a cluster / multiple instances behind one port.
CMD ["node", "server.js"]
