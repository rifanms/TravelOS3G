# Stage 1: Build
FROM node:22-alpine AS builder

WORKDIR /app

# URL backend untuk route handler proxy. Nilai ini bisa di-inline saat build,
# jadi disetel di sini (dan lagi di stage runner) agar konsisten.
ENV BACKEND_URL=http://backend:8000
# Docker memakai output standalone (server.js); lihat next.config.ts.
ENV NEXT_OUTPUT=standalone

COPY package.json .
RUN npm install

COPY . .
RUN npm run build

# Stage 2: Production
FROM node:22-alpine AS runner

WORKDIR /app

ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1
# Dibaca saat runtime oleh route handler proxy (bukan oleh browser).
ENV BACKEND_URL=http://backend:8000

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

# Copy standalone output
COPY --from=builder /app/.next/standalone ./
COPY --from=builder /app/.next/static ./.next/static
COPY --from=builder /app/public ./public

RUN chown -R nextjs:nodejs /app

USER nextjs

EXPOSE 3000

CMD ["node", "server.js"]
