FROM node:24.22.3-alpine

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY index.html vite.config.js ./
COPY src ./src
RUN npm run build

ENV BACKEND_URL=http://backend:8000
EXPOSE 5173

HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=10 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:5173/"]

CMD ["npx", "vite", "preview"]
