# Operator console.
#
# Multi-stage: dependencies, build, then a minimal runtime that carries only the
# standalone output and runs as a non-root user.

FROM node:22-alpine AS deps
RUN corepack enable
WORKDIR /srv

COPY package.json pnpm-workspace.yaml pnpm-lock.yaml ./
COPY apps/web/package.json apps/web/
COPY packages/ui/package.json packages/ui/
COPY packages/api-client/package.json packages/api-client/
COPY packages/config-ui-metadata/package.json packages/config-ui-metadata/

RUN pnpm install --frozen-lockfile

FROM node:22-alpine AS build
RUN corepack enable
WORKDIR /srv

COPY --from=deps /srv/node_modules ./node_modules
COPY --from=deps /srv/apps/web/node_modules ./apps/web/node_modules
COPY . .

ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm --filter @wholesale-os/web build

FROM node:22-alpine AS runtime
WORKDIR /srv

ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000

RUN addgroup -g 10001 -S app && adduser -u 10001 -S app -G app

COPY --from=build --chown=app:app /srv/apps/web/.next/standalone ./
COPY --from=build --chown=app:app /srv/apps/web/.next/static ./apps/web/.next/static
COPY --from=build --chown=app:app /srv/apps/web/public ./apps/web/public

USER app
EXPOSE 3000

HEALTHCHECK --interval=15s --timeout=5s --start-period=15s --retries=5 \
    CMD node -e "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"

CMD ["node", "apps/web/server.js"]
