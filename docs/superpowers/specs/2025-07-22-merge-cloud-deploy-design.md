# 合并两个 Django 项目并部署上云 — 设计文档

## 概述

将现有的两个独立 Django 项目（个人简历网站 + 博客系统）合并到统一的 Docker Compose 部署体系中，使用域名 zygeli.cn 提供服务。

## 架构

```
用户浏览器 ──→ Nginx 容器 (80/443)
                  ├── /         → resume 容器 (:8000)   — 简历网站
                  └── /blog/    → blog 容器  (:8000)   — 博客系统 (FORCE_SCRIPT_NAME)
                                      │
                                      └── mysql 容器 (:3306)  — 博客数据库
```

### 容器编排

| 容器 | 镜像 | 暴露端口 | 说明 |
|------|------|---------|------|
| nginx | nginx:alpine | 80, 443 | 反向代理 + SSL 终端 |
| resume | python:3.12-slim (自建) | 8000 | 简历 Django 项目 |
| blog | python:3.12-slim (自建) | 8000 | 博客 Django 项目 |
| mysql | mysql:8.0 | 3306 | 博客数据库 |

### 路由规则

- `zygeli.cn/` → 反向代理到 resume:8000
- `zygeli.cn/static/` → resume 容器处理
- `zygeli.cn/blog/` → Nginx 剥离 `/blog` 前缀后转发到 blog:8000
- 博客通过 `FORCE_SCRIPT_NAME = '/blog'` 生成正确的 URL 前缀

## 目录结构

```
合并上云/
├── resume/                          # 简历项目
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── resume_website/              # Django settings
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── home/                        # 主应用
│   ├── static/
│   └── templates/
│
├── blog/                            # 博客项目
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── blog_project/                # Django settings
│   │   ├── settings.py              # + FORCE_SCRIPT_NAME='/blog'
│   │   ├── urls.py
│   │   └── wsgi.py
│   ├── blog/                        # 博客应用
│   ├── templates/
│   ├── static/
│   └── media/
│
├── nginx/
│   ├── nginx.conf                   # 路由 + SSL 配置
│   └── ssl/                         # 证书挂载卷
│
├── docker-compose.yml               # 主编排文件
├── .env                             # 环境变量
└── docs/
    └── superpowers/
        └── specs/
            └── 2025-07-22-merge-cloud-deploy-design.md
```

## 关键配置

### 博客 Settings 改动

```python
# blog_project/settings.py 新增
FORCE_SCRIPT_NAME = '/blog'
USE_X_FORWARDED_HOST = True
```

### Nginx 配置

```nginx
server {
    listen 80;
    server_name zygeli.cn;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl;
    server_name zygeli.cn;

    ssl_certificate /etc/nginx/ssl/live/zygeli.cn/fullchain.pem;
    ssl_certificate_key /etc/nginx/ssl/live/zygeli.cn/privkey.pem;

    location /blog/ {
        proxy_pass http://blog:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        proxy_pass http://resume:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Docker Compose 核心

```yaml
services:
  mysql:
    image: mysql:8.0
    volumes:
      - mysql_data:/var/lib/mysql
    env_file: .env
    restart: always

  resume:
    build: ./resume
    restart: always

  blog:
    build: ./blog
    depends_on:
      - mysql
    env_file: .env
    restart: always

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/conf.d:/etc/nginx/conf.d
      - ./nginx/ssl:/etc/nginx/ssl
    depends_on:
      - resume
      - blog
    restart: always

  certbot:
    image: certbot/certbot
    volumes:
      - ./nginx/ssl:/etc/letsencrypt
      - ./nginx/html:/var/www/html
    entrypoint: "/bin/sh -c 'trap exit TERM; while :; do certbot renew; sleep 12h & wait $${!}; done;'"

volumes:
  mysql_data:
```

## 网站代码改动

### resume/home/data.py

| 位置 | 原值 | 新值 |
|------|------|------|
| PERSONAL["blog_url"] | `https://blog.zhangyile.com` | `/blog/` |
| demo_url (项目1) | `https://zygeli.cn` | `/blog/` |

## HTTPS 部署流程

1. 首次启动 HTTP-only Nginx
2. 手动运行 certbot 获取证书
3. 切换为 HTTPS 配置并重启
4. certbot 伴生容器自动续期（每12小时检查）

## 数据持久化

- MySQL 数据：`mysql_data` 命名卷
- 博客媒体文件（用户上传）：`blog_media` 命名卷
- SSL 证书：`./nginx/ssl` 绑定挂载

## 安全考虑

- 数据库密码通过 `.env` 文件注入，不写在 docker-compose.yml 中
- Nginx 强制 HTTP → HTTPS 跳转
- 各容器以非 root 用户运行（待 Dockerfile 完善）
- Django `SECRET_KEY` 通过环境变量注入
