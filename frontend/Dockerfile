FROM node:24-alpine AS build

WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ARG API_UPSTREAM=http://api:8000
ARG ADMIN_ROUTE_SECRET=
ENV API_UPSTREAM=$API_UPSTREAM
ENV ADMIN_ROUTE_SECRET=$ADMIN_ROUTE_SECRET
RUN npm run build

FROM node:24-alpine

WORKDIR /app
ENV NODE_ENV=production
ENV HOSTNAME=0.0.0.0
ENV PORT=3000
RUN addgroup -S next && adduser -S next -G next
COPY --from=build /app/public ./public
COPY --from=build --chown=next:next /app/.next/standalone ./
COPY --from=build --chown=next:next /app/.next/static ./.next/static
USER next
EXPOSE 3000
HEALTHCHECK --interval=5s --timeout=5s --start-period=20s --retries=20 \
  CMD node -e "fetch('http://127.0.0.1:3000').then((r)=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "server.js"]
