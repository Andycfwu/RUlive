FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS base
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /srv/transit
FROM base AS deps
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

FROM scratch AS schedule
FROM deps AS build
COPY . .
ARG GTFS_SHA256=synthetic
ARG GTFS_RETRIEVED
RUN --mount=type=bind,from=schedule,target=/schedule \
    if [ "$GTFS_SHA256" = synthetic ]; then mkdir -p public && node scripts/synthetic-network.mjs; \
    else test -n "$GTFS_RETRIEVED" && test "$(sha256sum /schedule/candidate.zip | cut -d' ' -f1)" = "$GTFS_SHA256" && node scripts/import-gtfs.mjs /schedule/candidate.zip && \
        if [ -f /schedule/walking-v1.json ]; then install -m 0644 /schedule/walking-v1.json public/walking-v1.json; fi; fi
RUN npm run build && rm -rf .next/cache

FROM deps AS prod
RUN npm prune --omit=dev --no-audit --no-fund

FROM base AS runtime
ENV NODE_ENV=production TRANSIT_SHARED_ONLY=1
COPY --from=prod /srv/transit/node_modules ./node_modules
COPY package.json next.config.mjs ./
COPY --from=build /srv/transit/.next ./.next
COPY --from=build /srv/transit/public ./public
COPY --from=build /srv/transit/app/gtfs.json ./app/
COPY --from=build /srv/transit/.gtfs/trips.json ./.gtfs/
COPY core ./core
COPY api ./api
COPY ingestion ./ingestion
COPY scripts/load-profile.mjs scripts/probe.mjs scripts/monitor.mjs ./scripts/
RUN install -d -m 0700 -o node -g node /var/lib/rulive-fleet
USER node
CMD ["node","node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p","4188"]
