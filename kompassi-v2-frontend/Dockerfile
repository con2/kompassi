FROM node:26.15.1 AS deps
WORKDIR /usr/src/app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:26.15.1 AS builder
WORKDIR /usr/src/app
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /usr/src/app/node_modules ./node_modules
COPY package.json package-lock.json next.config.ts tsconfig.json eslint.config.mjs ./
# COPY public public
COPY src src
RUN npm run build
RUN mv .next/standalone/node_modules /standalone-node_modules

FROM node:26.15.1-slim AS runner
WORKDIR /usr/src/app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
ENV PORT=3000
COPY --from=builder /standalone-node_modules ./node_modules
COPY --from=builder /usr/src/app/.next/standalone ./
# COPY --from=builder /usr/src/app/public public
COPY --from=builder /usr/src/app/.next/static .next/static
CMD ["node", "server.js"]
