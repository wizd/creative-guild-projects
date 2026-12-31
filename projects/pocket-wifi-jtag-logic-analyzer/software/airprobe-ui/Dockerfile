# syntax=docker/dockerfile:1

FROM node:22.14.0-alpine AS builder
WORKDIR /app
COPY package.json tsconfig.json ./
COPY src ./src
RUN npm install --no-audit --no-fund typescript@5.8.3 @types/node@22.14.0 \
    && npx tsc -p tsconfig.json

FROM node:22.14.0-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=8080
ENV HOST=0.0.0.0
ENV AIRPROBE_MODE=simulator

RUN addgroup -S -g 10001 airprobe && adduser -S -u 10001 -G airprobe airprobe
COPY --from=builder /app/dist ./dist
COPY public ./public
COPY package.json ./

USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD ["node", "-e", "fetch('http://127.0.0.1:8080/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"]

CMD ["node", "dist/server.js"]
