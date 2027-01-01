# syntax=docker/dockerfile:1
FROM node:22-slim AS builder

WORKDIR /app
COPY package.json tsconfig.json ./
COPY scripts ./scripts
COPY src ./src

RUN corepack enable && pnpm install --no-frozen-lockfile && pnpm run build

FROM node:22-slim AS runtime

WORKDIR /app
ENV NODE_ENV=production
ENV PORT=8080
ENV HOST=0.0.0.0
ENV AQUAGUARD_DB_PATH=/data/aquaguard.sqlite

RUN groupadd --system --gid 10001 aquaguard && useradd --system --uid 10001 --gid 10001 --home /app aquaguard \
    && mkdir -p /data && chown -R 10001:10001 /data /app

COPY --from=builder --chown=10001:10001 /app/package.json ./
COPY --from=builder --chown=10001:10001 /app/dist ./dist

USER 10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:' + (process.env.PORT || 8080) + '/healthz').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"]

CMD ["node", "dist/main.js"]
