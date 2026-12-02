# ---- build stage ----
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
# Browser-facing API base (relative by default, proxied by nginx).
ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
RUN npm run build

# ---- runtime stage: unprivileged nginx serving static files + API proxy ----
FROM nginxinc/nginx-unprivileged:1.27-alpine
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
# Remove the image's default server so only our template is active.
USER root
RUN rm -f /etc/nginx/conf.d/default.conf && chown -R nginx:nginx /etc/nginx/conf.d
USER nginx
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -qO- "http://127.0.0.1:${FRONTEND_PORT}/" >/dev/null || exit 1
