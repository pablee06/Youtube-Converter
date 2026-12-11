# Build the official bgutil provider dependencies with the version pinned
# to the matching yt-dlp plugin below.
FROM node:26-bookworm-slim AS provider-deps
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git clone --depth 1 --branch 2.0.2 https://github.com/Brainicism/bgutil-ytdlp-pot-provider.git .
WORKDIR /src/server
RUN npm ci --omit=dev --no-audit --no-fund

# Prepare the provider with the Deno runtime, following its upstream Docker build.
FROM denoland/deno:debian-2.9.5 AS provider-runtime
USER deno
WORKDIR /app
ENV DENO_DIR=/app/.cache/deno
ENV DENO_NO_PROMPT=1 DENO_NO_UPDATE_CHECK=1
COPY --from=provider-deps --chown=deno:deno /src/server/package.json /src/server/package-lock.json /src/server/deno.lock /src/server/tsconfig.json ./
COPY --from=provider-deps --chown=deno:deno /src/server/node_modules ./node_modules
COPY --from=provider-deps --chown=deno:deno /src/server/types ./types
COPY --from=provider-deps --chown=deno:deno /src/server/src ./src
RUN deno cache --frozen src/main.ts

# Final API image: Python/FastAPI + FFmpeg + local Deno PO-token service.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg ca-certificates curl tini \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app

COPY --from=provider-runtime /usr/bin/deno /usr/bin/deno
COPY --from=provider-runtime /app /opt/bgutil
ENV DENO_DIR=/opt/bgutil/.cache/deno
ENV DENO_NO_PROMPT=1 DENO_NO_UPDATE_CHECK=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY start.sh ./start.sh

ENV PORT=8000
EXPOSE 8000
ENTRYPOINT ["tini", "--"]
CMD ["sh", "/app/start.sh"]
