FROM node:22.14-alpine3.21 AS builder
WORKDIR /app
COPY package.json tsconfig.json ./
COPY src ./src
RUN npm install --no-save typescript@5.7.3 && npx tsc

FROM node:22.14-alpine3.21 AS runner
WORKDIR /app
ENV NODE_ENV=production \
    HOST=0.0.0.0 \
    PORT=3089 \
    SMARTPLUG_DB_PATH=/data/smartplug.db

RUN mkdir -p /data && chown -R node:node /data /app
COPY --from=builder --chown=node:node /app/dist ./dist
COPY --chown=node:node package.json ./
COPY --chown=node:node public ./public

USER 1000:1000
EXPOSE 3089
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:3089/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"]

CMD ["node", "--no-warnings=ExperimentalWarning", "dist/server.js"]
