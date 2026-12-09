# 7Vid Studio: build estático (Vite) servido pelo nginx, que também encaminha /api para o 7Vid Server.
# Contexto de build = raiz do repositório (o Studio lê o schema e os modelos do motor em engine/configs).
FROM node:26-alpine AS build
WORKDIR /repo/src/frontend
COPY src/frontend/package.json src/frontend/package-lock.json ./
RUN npm ci
COPY engine/configs /repo/engine/configs
COPY src/frontend ./
# VITE_GOOGLE_CLIENT_ID: ID OAuth do Google (Web). VITE_DEMO: "toggle" mostra o navegador de telas e o modo
# demonstração; "true" força a demonstração; vazio (produção) desliga os dois.
ARG VITE_GOOGLE_CLIENT_ID=""
ARG VITE_DEMO=""
ENV VITE_GOOGLE_CLIENT_ID=$VITE_GOOGLE_CLIENT_ID VITE_DEMO=$VITE_DEMO
RUN npm run build

FROM nginx:1.29-alpine
COPY src/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /repo/src/frontend/dist /usr/share/nginx/html
EXPOSE 80
