# Local development only. The code is mounted over /app, so edits apply without a rebuild.
FROM node:24-slim
ENV NEXT_TELEMETRY_DISABLED=1
WORKDIR /app
RUN chown node:node /app
USER node
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci && mkdir .next
