FROM node:20-alpine AS build
WORKDIR /app
RUN corepack enable
COPY package.json pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY . .
# NEXT_PUBLIC_* vars are inlined at build time; browsers reach the
# services through published host ports, not the compose network.
ARG NEXT_PUBLIC_AGENT_URL=http://localhost:8000
ARG NEXT_PUBLIC_API_URL=http://localhost:8080
RUN pnpm build

FROM node:20-alpine
WORKDIR /app
RUN corepack enable
COPY --from=build /app ./
EXPOSE 3000
CMD ["pnpm", "start"]
