#!/bin/sh
# Creates a self-signed certificate on first start unless tls.crt / tls.key already exist.
set -e
dir=/etc/nginx/certs
if [ -f "$dir/tls.crt" ] && [ -f "$dir/tls.key" ]; then
    exit 0
fi
echo "No certificate in webui-tls/certs, creating a self-signed one for ${TLS_HOSTNAME}"
command -v openssl >/dev/null || apk add --no-cache openssl >/dev/null
case "$TLS_HOSTNAME" in
    *[!0-9.]*) san="DNS:${TLS_HOSTNAME},DNS:localhost,IP:127.0.0.1" ;;
    *)         san="IP:${TLS_HOSTNAME},DNS:localhost,IP:127.0.0.1" ;;
esac
openssl req -x509 -newkey rsa:2048 -nodes -days 825 \
    -subj "/CN=${TLS_HOSTNAME}" -addext "subjectAltName=${san}" \
    -keyout "$dir/tls.key" -out "$dir/tls.crt" 2>/dev/null
