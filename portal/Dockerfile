FROM node:22-slim AS base
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1

FROM base AS build
RUN npm install -g pnpm@12.18.0
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
# O destino do repasse de /api é gravado no `next build`: outro endereço exige outro build.
ARG API_INTERNA=http://api:8000
ENV API_INTERNA=$API_INTERNA
RUN pnpm build

FROM base
ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0
# O proxy.ts pergunta à API, em execução, quem pode abrir /admin.
ARG API_INTERNA=http://api:8000
ENV API_INTERNA=$API_INTERNA
# Os arquivos ficam do root; o processo só lê.
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
COPY --from=build /app/public ./public
RUN mkdir -p .next/cache && chown node:node .next/cache
USER node
EXPOSE 3000
CMD ["node", "server.js"]
