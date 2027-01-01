# Multi-stage production Dockerfile for NurseryGuard Local Parent Web Console
# Zero external runtime dependencies; built-in Node 22 SQLite; non-root user.

FROM node:22-bookworm-slim AS builder
WORKDIR /app
COPY package.json tsconfig.json ./
COPY src ./src
RUN npm install --no-audit --no-fund && npm run build

FROM node:22-bookworm-slim AS runtime
WORKDIR /app
ENV NODE_ENV=production
ENV HOST=0.0.0.0
ENV PORT=8093
ENV NG_DB_PATH=/app/data/nurseryguard.db
ENV NG_ALLOW_LAN_ONLY=1

COPY --from=builder /app/package.json ./
COPY --from=builder /app/dist ./dist
COPY public ./public

RUN mkdir -p /app/data && chown -R node:node /app
USER node

EXPOSE 8093
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:8093/health').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"]

CMD ["node", "dist/server.js"]
