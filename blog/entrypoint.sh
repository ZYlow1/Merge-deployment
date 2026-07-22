#!/bin/bash
set -e

echo "等待 MySQL 就绪..."
while ! nc -z "$DB_HOST" 3306; do
  sleep 1
done
echo "MySQL 已就绪"

echo "执行数据库迁移..."
python manage.py migrate --noinput

echo "启动 Gunicorn..."
exec gunicorn personal_blog.wsgi:application --bind 0.0.0.0:8000 --workers 2
