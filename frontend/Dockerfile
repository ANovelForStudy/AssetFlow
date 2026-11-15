FROM oven/bun:1.4.4-alpine AS base
WORKDIR /app

FROM base AS dependencies
COPY package.json bun.lock ./
RUN bun install --frozen-lockfile

FROM dependencies AS development
COPY . .
EXPOSE 3000
CMD ["bun", "run", "dev"]

FROM dependencies AS test
COPY . .
RUN bun run test && bun run typecheck

FROM dependencies AS builder
COPY . .
RUN bun run build

FROM dependencies AS static
COPY . .
RUN bun --bun node_modules/nuxt/bin/nuxt.mjs generate

FROM nginxinc/nginx-unprivileged:1.28-alpine AS gateway
COPY --from=static /app/.output/public /usr/share/nginx/html
EXPOSE 8080

FROM oven/bun:1.4.4-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production \
    NITRO_HOST=0.0.0.0 \
    NITRO_PORT=3000
RUN addgroup -S app && adduser -S app -G app
COPY --from=builder --chown=app:app /app/.output ./.output
USER app
EXPOSE 3000
CMD ["bun", "run", ".output/server/index.mjs"]
