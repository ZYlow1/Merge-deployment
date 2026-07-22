# 合并上云实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将简历网站（Resume website）和博客系统（django_blog）合并为一个 Docker Compose 项目，部署到阿里云 VPS，域名 zygeli.cn → 简历，zygeli.cn/blog → 博客。

**Architecture:** Docker Compose 编排四个容器：nginx（反向代理 + SSL）、resume（简历 Django）、blog（博客 Django）、mysql（博客数据库）。Nginx 通过 `/blog/` → `blog:8000/` 路径剥离 + FORCE_SCRIPT_NAME 方案实现子路径托管。

**Tech Stack:** Docker + Docker Compose, Nginx, Django 5.x, MySQL 8.0, Gunicorn, Certbot

## Global Constraints

- 博客使用 FORCE_SCRIPT_NAME='/blog' 生成正确 URL 前缀
- Nginx 剥离 /blog 前缀后转发到 blog 容器
- 所有敏感信息通过 .env 文件注入
- HTTPS 使用 Let's Encrypt 自动管理
- 简历的 blog_url 和 demo_url 改为 /blog/

---

### Task 1: 准备目录结构并复制项目文件

**Files:**
- Create: `合并上云/resume/` 及其子目录
- Create: `合并上云/blog/` 及其子目录
- Create: `合并上云/nginx/` 及其子目录
- Copy: 从 `Resume website - 副本/` 复制文件到 `合并上云/resume/`
- Copy: 从 `django_blog/` 复制文件到 `合并上云/blog/`

- [ ] **Step 1: 创建目标目录结构**

```bash
cd "D:/.py项目/合并上云"
mkdir -p resume/config resume/home resume/templates resume/static/certificates resume/.vscode
mkdir -p blog/personal_blog blog/blog/blog blog/templates/blog/widgets blog/templates/registration blog/templates/admin blog/static/css blog/static/fonts blog/static/images blog/static/js blog/media/avatars blog/media/posts/images blog/media/site blog/blog/migrations blog/blog/management/commands blog/blog/templatetags
mkdir -p nginx/conf.d nginx/html
mkdir -p docs/superpowers/plans
```

- [ ] **Step 2: 复制简历项目文件**

```bash
cd "D:/.py项目/合并上云"
cp "Resume website - 副本/manage.py" resume/
cp "Resume website - 副本/requirements.txt" resume/
cp "Resume website - 副本/config/"*.py resume/config/
cp "Resume website - 副本/home/"*.py resume/home/
cp "Resume website - 副本/home/templatetags/"*.py resume/home/templatetags/
cp "Resume website - 副本/static/"* resume/static/
cp "Resume website - 副本/static/certificates/"* resume/static/certificates/
cp "Resume website - 副本/templates/"*.html resume/templates/
```

- [ ] **Step 3: 复制博客项目文件**

```bash
cd "D:/.py项目/合并上云"
cp django_blog/manage.py blog/
cp django_blog/requirements.txt blog/
cp django_blog/personal_blog/*.py blog/personal_blog/
cp django_blog/blog/*.py blog/blog/
cp django_blog/blog/migrations/*.py blog/blog/migrations/
cp django_blog/blog/management/commands/*.py blog/blog/management/commands/
cp django_blog/blog/templatetags/*.py blog/blog/templatetags/
cp django_blog/templates/*.html blog/templates/
cp django_blog/templates/blog/*.html blog/templates/blog/
cp django_blog/templates/blog/widgets/*.html blog/templates/blog/widgets/
cp django_blog/templates/registration/*.html blog/templates/registration/
cp django_blog/templates/admin/*.html blog/templates/admin/
cp django_blog/static/css/*.css blog/static/css/
cp django_blog/static/fonts/* blog/static/fonts/
cp django_blog/static/images/* blog/static/images/
cp django_blog/static/js/*.js blog/static/js/
cp django_blog/media/avatars/* blog/media/avatars/
cp django_blog/media/posts/images/* blog/media/posts/images/
cp django_blog/media/site/* blog/media/site/
```

验证：
```bash
echo "=== 简历文件 ===" && find resume -type f | wc -l
echo "=== 博客文件 ===" && find blog -type f | wc -l
```

---

### Task 2: 修改简历项目的 URL 链接

**Files:**
- Modify: `resume/home/data.py`

**Interfaces:**
- Consumes: 简历项目现有的 data.py 数据结构
- Produces: 更新后的 blog_url 和 demo_url

- [ ] **Step 1: 修改 blog_url**

`resume/home/data.py:13`
```
"blog_url": "https://blog.zhangyile.com"
```
改为：
```
"blog_url": "/blog/"
```

- [ ] **Step 2: 修改博客项目的 demo_url**

`resume/home/data.py:129`（项目1：Django 个人博客平台）
```
"demo_url": "https://zygeli.cn",
```
改为：
```
"demo_url": "/blog/",
```

- [ ] **Step 3: 验证修改**

```bash
cd "D:/.py项目/合并上云"
grep -n "blog_url\|demo_url" resume/home/data.py
```
确认输出：
```
13:    "blog_url": "/blog/",
129:        "demo_url": "/blog/",
```

---

### Task 3: 配置博客项目的 Django Settings 适配 Docker 环境

**Files:**
- Modify: `blog/personal_blog/settings.py`

**Interfaces:**
- Consumes: 博客现有的 settings.py
- Produces: 适配 Docker 部署的 settings.py（FORCE_SCRIPT_NAME、数据库连接、ALLOWED_HOSTS）

- [ ] **Step 1: 添加 FORCE_SCRIPT_NAME 和相关配置**

在 `blog/personal_blog/settings.py` 中（建议放在文件开头，import 之后）：

```python
# Docker 部署配置
FORCE_SCRIPT_NAME = '/blog'
USE_X_FORWARDED_HOST = True
USE_X_FORWARDED_PORT = True

# 如果 Nginx 设置了 X-Forwarded-Proto，让 Django 信任
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
```

- [ ] **Step 2: 配置 ALLOWED_HOSTS**

```python
ALLOWED_HOSTS = ['zygeli.cn', 'www.zygeli.cn', 'localhost', '127.0.0.1', 'blog']
```

- [ ] **Step 3: 修改数据库配置为环境变量方式**

将原有的 MySQL 配置改为从环境变量读取：

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME', 'blog'),
        'USER': os.environ.get('DB_USER', 'root'),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '3306'),
        'OPTIONS': {
            'charset': 'utf8mb4',
        },
    }
}
```

- [ ] **Step 4: 配置 STATIC_ROOT 和 MEDIA_ROOT（确保路径正确）**

```python
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

MEDIA_ROOT = BASE_DIR / 'media'
MEDIA_URL = '/media/'
```

注意：由于 FORCE_SCRIPT_NAME='/blog'，静态文件和媒体文件的 URL 会自动带上 `/blog` 前缀，即 `/blog/static/...` 和 `/blog/media/...`。Nginx 需要相应配置。

- [ ] **Step 5: 关闭 DEBUG**

```python
DEBUG = os.environ.get('DJANGO_DEBUG', 'False') == 'True'
```

---

### Task 4: 配置简历项目的 Django Settings 适配 Docker 环境

**Files:**
- Modify: `resume/config/settings.py`

**Interfaces:**
- Consumes: 简历现有的 settings.py
- Produces: 适配 Docker 部署的 settings.py

- [ ] **Step 1: 配置 ALLOWED_HOSTS**

```python
ALLOWED_HOSTS = ['zygeli.cn', 'www.zygeli.cn', 'localhost', '127.0.0.1', 'resume']
```

- [ ] **Step 2: 配置 SECRET_KEY 从环境变量读取**

```python
import os
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'fallback-dev-key-change-in-production')
```

- [ ] **Step 3: 关闭 DEBUG**

```python
DEBUG = os.environ.get('DJANGO_DEBUG', 'False') == 'True'
```

- [ ] **Step 4: 配置 STATIC_ROOT**

```python
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
```

- [ ] **Step 5: 添加 Gunicorn 所需配置（可选，用于健康检查）**

---

### Task 5: 创建 Dockerfile

**Files:**
- Create: `resume/Dockerfile`
- Create: `blog/Dockerfile`
- Create: `resume/entrypoint.sh`
- Create: `blog/entrypoint.sh`

- [ ] **Step 1: 创建 resume/Dockerfile**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir gunicorn -r requirements.txt

# 复制项目文件
COPY . .

# 收集静态文件
RUN python manage.py collectstatic --noinput

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2"]
```

- [ ] **Step 2: 创建 blog/Dockerfile**

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# 安装系统依赖（mysqlclient 需要）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir gunicorn -r requirements.txt

# 复制项目文件
COPY . .

# 收集静态文件
RUN python manage.py collectstatic --noinput

# 暴露端口
EXPOSE 8000

# 等待 MySQL 就绪并启动
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
```

- [ ] **Step 3: 创建 blog/entrypoint.sh**

```bash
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
```

注意：entrypoint.sh 中使用了 `nc`（netcat），Dockerfile 中需要安装：
```dockerfile
RUN apt-get update && apt-get install -y --no-install-recommends \
    netcat-openbsd \
    ...
```

---

### Task 6: 创建 Nginx 配置

**Files:**
- Create: `nginx/conf.d/default.conf`
- Create: `nginx/Dockerfile`

- [ ] **Step 1: 创建 nginx/conf.d/default.conf**

```nginx
# HTTP → HTTPS 重定向
server {
    listen 80;
    server_name zygeli.cn www.zygeli.cn;

    # Let's Encrypt HTTP 验证
    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    location / {
        return 301 https://$host$request_uri;
    }
}

# HTTPS 服务
server {
    listen 443 ssl http2;
    server_name zygeli.cn www.zygeli.cn;

    # SSL 证书（首次需手动获取）
    ssl_certificate /etc/nginx/ssl/live/zygeli.cn/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/live/zygeli.cn/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    # 博客 - 剥离 /blog 前缀后转发
    location /blog/ {
        proxy_pass http://blog:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 博客静态文件（通过 Django 容器处理）
    location /blog/static/ {
        proxy_pass http://blog:8000/static/;
        proxy_set_header Host $host;
    }

    # 博客媒体文件
    location /blog/media/ {
        proxy_pass http://blog:8000/media/;
        proxy_set_header Host $host;
    }

    # 简历
    location / {
        proxy_pass http://resume:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

- [ ] **Step 2: 创建 nginx/Dockerfile（可选，如果不需要自定义，直接用官方 nginx:alpine 镜像）**

```dockerfile
FROM nginx:alpine

# 安装 certbot 插件（如果需要）
RUN apk add --no-cache certbot-nginx

COPY conf.d/default.conf /etc/nginx/conf.d/default.conf
```

---

### Task 7: 创建 Docker Compose 和 .env 文件

**Files:**
- Create: `docker-compose.yml`
- Create: `.env`

- [ ] **Step 1: 创建 .env 文件**

```env
# Django
DJANGO_SECRET_KEY=your-secret-key-here-change-in-production

# MySQL
MYSQL_ROOT_PASSWORD=your-strong-password-here
DB_NAME=blog
DB_USER=root
DB_PASSWORD=your-strong-password-here
DB_HOST=mysql
DB_PORT=3306

# 博客数据库初始化
MYSQL_DATABASE=blog
```

- [ ] **Step 2: 创建 docker-compose.yml**

```yaml
version: '3.8'

services:
  mysql:
    image: mysql:8.0
    container_name: blog_mysql
    restart: unless-stopped
    volumes:
      - mysql_data:/var/lib/mysql
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
      MYSQL_DATABASE: ${DB_NAME}
      MYSQL_CHARACTER_SET_SERVER: utf8mb4
      MYSQL_COLLATION_SERVER: utf8mb4_unicode_ci
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      timeout: 10s
      retries: 10

  resume:
    build: ./resume
    container_name: resume_web
    restart: unless-stopped
    environment:
      DJANGO_SECRET_KEY: ${DJANGO_SECRET_KEY}
      DJANGO_DEBUG: "False"

  blog:
    build: ./blog
    container_name: blog_web
    restart: unless-stopped
    depends_on:
      mysql:
        condition: service_healthy
    environment:
      DJANGO_SECRET_KEY: ${DJANGO_SECRET_KEY}
      DJANGO_DEBUG: "False"
      DB_HOST: ${DB_HOST}
      DB_PORT: ${DB_PORT}
      DB_NAME: ${DB_NAME}
      DB_USER: ${DB_USER}
      DB_PASSWORD: ${DB_PASSWORD}
    volumes:
      - blog_media:/app/media

  nginx:
    build: ./nginx
    container_name: web_nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/conf.d:/etc/nginx/conf.d
      - ./nginx/ssl:/etc/nginx/ssl
      - ./nginx/html:/var/www/html
    depends_on:
      - resume
      - blog

  certbot:
    image: certbot/certbot
    container_name: blog_certbot
    volumes:
      - ./nginx/ssl:/etc/letsencrypt
      - ./nginx/html:/var/www/html
    entrypoint: >
      /bin/sh -c "
      trap exit TERM;
      while :; do
        certbot renew --webroot -w /var/www/html;
        sleep 12h & wait \$\${!};
      done;
      "

volumes:
  mysql_data:
  blog_media:
```

- [ ] **Step 3: 添加 .gitignore**

```gitignore
# 环境变量（含密码）
.env

# SSL 证书
nginx/ssl/

# Python
__pycache__/
*.pyc
*.pyo
.venv/

# IDE
.vscode/
.idea/

# 媒体文件
blog/media/*
!blog/media/.gitkeep

# 静态文件收集目录
**/staticfiles/

# Docker
nginx/html/.well-known/
```

---

### Task 8: 首次部署——上传到阿里云服务器

**Requires:** 服务器 SSH 访问、Docker 和 Docker Compose 已安装

- [ ] **Step 1: 服务器安装 Docker 和 Docker Compose**

```bash
# 阿里云 CentOS/Alibaba Cloud Linux
sudo yum install -y yum-utils
sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
sudo yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo systemctl start docker
sudo systemctl enable docker
```

- [ ] **Step 2: 将项目文件传输到服务器**

```bash
cd "D:/.py项目/合并上云"
# 排除大文件和敏感信息
tar --exclude='.env' --exclude='nginx/ssl' --exclude='blog/media/*' --exclude='**/__pycache__' --exclude='**/.venv' -czf deploy.tar.gz resume blog nginx docker-compose.yml .env.example docs/
scp deploy.tar.gz root@你的服务器IP:/root/
```

- [ ] **Step 3: 服务器上解压并准备**

```bash
ssh root@你的服务器IP
mkdir -p /root/zygeli
cd /root/zygeli
tar xzf ~/deploy.tar.gz
# 上传 .env 文件（含真实密码）
# 或者手动创建
```

- [ ] **Step 4: 首次以 HTTP 模式启动（获取 SSL 证书前）**

先创建不带 SSL 的 Nginx 配置（临时），或者注释掉 HTTPS server block：

```bash
cd /root/zygeli
# 先启动 MySQL 和 Django 服务
docker compose up -d mysql resume blog
# 检查日志
docker compose logs blog
```

- [ ] **Step 5: 获取 Let's Encrypt SSL 证书**

```bash
# 启动 nginx（仅 HTTP 模式）
docker compose up -d nginx

# 手动运行 certbot 获取证书
docker compose run --rm certbot certonly --webroot -w /var/www/html \
  -d zygeli.cn -d www.zygeli.cn \
  --email 你的邮箱 \
  --agree-tos --no-eff-email
```

- [ ] **Step 6: 重启 Nginx 启用 HTTPS**

```bash
# 确认证书已生成
ls /root/zygeli/nginx/ssl/live/zygeli.cn/

# 重启所有服务
docker compose up -d
```

- [ ] **Step 7: 验证部署**

```bash
# 检查所有容器运行状态
docker compose ps

# 查看日志
docker compose logs nginx
docker compose logs resume
docker compose logs blog

# 测试 HTTP 重定向
curl -I http://zygeli.cn

# 测试 HTTPS 简历
curl -I https://zygeli.cn

# 测试 HTTPS 博客
curl -I https://zygeli.cn/blog/
```

---

### 回滚方案

如果部署出现问题：

```bash
# 停止所有服务
cd /root/zygeli && docker compose down

# 回退到之前的版本
# 如果有 git 仓库：
git checkout .
# 或者重新部署旧版本
```

---

### 注意事项

1. **博客数据库迁移**：首次启动会自动执行 `migrate`，需要确保 blog 容器能正常访问 MySQL
2. **媒体文件迁移**：博客已有的媒体文件（用户头像、文章图片）已复制到 `blog/media/`，需要确保 Docker volume 挂载正确
3. **防火墙**：阿里云安全组需要开放端口 80 和 443
4. **域名解析**：确认 zygeli.cn 的 A 记录已指向服务器 IP
5. **定时任务**：如果博客有定时任务（如清理过期会话），需要在 blog 容器中添加 cron 或使用其他方式处理
