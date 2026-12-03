FROM nginx:1.27-alpine

RUN apk add --no-cache openssl

COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY generate-self-signed-cert.sh /docker-entrypoint.d/40-generate-self-signed-cert.sh
RUN sed -i 's/\r$//' /docker-entrypoint.d/40-generate-self-signed-cert.sh \
    && chmod +x /docker-entrypoint.d/40-generate-self-signed-cert.sh

EXPOSE 80 443
