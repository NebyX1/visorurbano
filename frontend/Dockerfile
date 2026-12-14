FROM node:22-alpine@sha256:2dcba0c1231f6aeb65339ab6c76a46f4c1e5f697de5a48243abdcbf50edbc498 AS build
WORKDIR /srv
COPY package*.json .npmrc ./
RUN npm ci --no-audit
COPY . .
ARG VITE_MARCAS_ORIGINALES=0
RUN npm run build
FROM nginxinc/nginx-unprivileged:stable-alpine@sha256:f5116ed4606f3eb015dd4a8e28cb9b351476dc0ad4bc6e9f93b19cec130cdf03
COPY --chmod=0755 15-visor.envsh /docker-entrypoint.d/15-visor.envsh
COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=build /srv/dist/ /usr/share/nginx/html/
EXPOSE 8080


