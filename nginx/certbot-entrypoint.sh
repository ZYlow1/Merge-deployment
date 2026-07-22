#!/bin/sh
# certbot 自动续期入口脚本
trap exit TERM
while :; do
  certbot renew --webroot -w /var/www/html
  sleep 12h &
  wait $!
done
