#!/bin/sh
# Genere un certificat TLS auto-signe si aucun n'est deja present dans le
# volume monte sur /etc/nginx/certs. En production, montez vos vrais
# certificats (Let's Encrypt ou autre) sur ce meme chemin : le script ne
# touche a rien s'ils existent deja.
set -e

CERT_DIR=/etc/nginx/certs

if [ ! -f "$CERT_DIR/server.crt" ] || [ ! -f "$CERT_DIR/server.key" ]; then
    mkdir -p "$CERT_DIR"
    echo "[proxy] Aucun certificat TLS trouve dans $CERT_DIR : generation d'un certificat auto-signe (developpement uniquement, a remplacer en production)."
    openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
        -keyout "$CERT_DIR/server.key" -out "$CERT_DIR/server.crt" \
        -subj "/C=GA/O=BGFIBank/CN=portail-apurement.local" \
        > /dev/null 2>&1
fi
