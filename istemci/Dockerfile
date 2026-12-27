FROM node:24-alpine AS derleme

WORKDIR /uygulama

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

ARG VITE_API_URL=/api
ENV VITE_API_URL=$VITE_API_URL

RUN npm run build

FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=derleme /uygulama/dist /usr/share/nginx/html

EXPOSE 80
