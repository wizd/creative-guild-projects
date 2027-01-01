FROM node:22.14-alpine AS builder
WORKDIR /app

COPY package.json tsconfig.json ./
RUN npm install --ignore-scripts --no-audit --no-fund

COPY src ./src
RUN npm run build

FROM node:22.14-alpine AS runtime
WORKDIR /app

ENV NODE_ENV=production \
    PORT=3000 \
    HOST=0.0.0.0 \
    DB_PATH=/data/dockpower.db \
    SIMULATOR_AUTO_START=true

RUN mkdir -p /data && chown -R node:node /data /app

COPY --chown=node:node package.json ./
COPY --from=builder --chown=node:node /app/dist ./dist
COPY --chown=node:node public ./public

USER node
EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:3000/api/health').then(r => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"]

CMD ["node", "dist/src/server.js"]
