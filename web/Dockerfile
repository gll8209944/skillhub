# FROM 用到的 ARG 必须出现在**第一个** FROM 之前，否则下一阶段 FROM ${NGINX_BASE} 会为空
ARG NODE_BASE=node:18-alpine
ARG NGINX_BASE=nginx:alpine
FROM ${NODE_BASE} AS builder

WORKDIR /app
COPY package.json ./
RUN npm install --frozen-lockfile 2>/dev/null || npm install

ARG VITE_KEYCLOAK_URL=http://localhost:28080
ARG VITE_API_BASE_URL=
ARG VITE_PYPI_INDEX_URL=
ENV VITE_KEYCLOAK_URL=$VITE_KEYCLOAK_URL
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_PYPI_INDEX_URL=$VITE_PYPI_INDEX_URL

COPY . .
RUN npm run build

FROM ${NGINX_BASE}
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
