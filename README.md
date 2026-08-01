#  简历 + 博客 一体化部署

> 个人简历网站（zygeli.cn）+ 博客系统（zygeli.cn/blog）合并部署方案

## 项目概述

将两个独立的 Django 项目合并为统一的 Docker Compose 部署体系：

- **简历网站** — 个人求职/作品集主页（终端风格深色主题）
- **博客系统** — 功能完整的个人博客（支持分类、标签、评论、点赞、收藏等）
- **统一域名** — `zygeli.cn` → 简历 | `zygeli.cn/blog` → 博客

## 技术栈

| 组件 | 技术 |
|------|------|
| 后端 | Django 5.x + Gunicorn |
| 前端 | Bootstrap 5 + Prism.js + CKEditor |
| 数据库 | MySQL 8.0（Docker 容器） |
| 反向代理 | Nginx（宿主机，非 Docker） |
| 容器化 | Docker Compose |
| SSL | Let's Encrypt（Certbot 自动续期） |
| 静态文件 | WhiteNoise |

## 架构

```
用户 → HTTPS :443
        │
    Nginx（宿主机）
        │
    ┌── /blog/ ───→ blog 容器 :8002 (FORCE_SCRIPT_NAME='/blog')
    │                     │
    │                     └── mysql 容器 :3306
    │
    └── / ─────────→ resume 容器 :8001
```

## 目录结构

```
合并上云/
├── resume/                    # 简历 Django 项目
│   ├── Dockerfile
│   ├── config/settings.py
│   ├── home/views.py
│   └── templates/
├── blog/                      # 博客 Django 项目
│   ├── Dockerfile
│   ├── personal_blog/settings.py
│   ├── blog/models.py
│   └── templates/
├── nginx/                     # Nginx 配置参考
│   └── zygeli.conf
├── docker-compose.yml         # 容器编排
├── .env.example               # 环境变量模板
├── deploy_on_server.sh        # 一键部署脚本
└── DEPLOY_GUIDE.md            # 部署指南
```

## 快速部署

### 前置条件
- 阿里云 VPS（CentOS 7+）
- 域名已备案并解析到服务器
- SSH 已连接服务器

### 一键部署

```bash
# 1. 打包
cd "D:/.py项目/合并上云"
tar --exclude='*.pyc' --exclude='__pycache__' --exclude='.venv' -czf deploy.tar.gz resume blog docker-compose.yml .env deploy_on_server.sh

# 2. 上传
scp deploy.tar.gz root@你的服务器IP:/root/

# 3. SSH 到服务器运行
ssh root@你的服务器IP
mkdir -p /root/zygeli && cd /root/zygeli
tar xzf /root/deploy.tar.gz
bash deploy_on_server.sh
```

### 部署后处理

1. **旧数据库迁移** — 如有旧数据需手动导出导入
2. **媒体文件** — 上传 `blog_media.tar.gz` 到 `/var/www/html/media/`
3. **补充 www 域名** — DNS 加记录后补证书

## 已知问题

- **Nginx + CentOS 7**：Docker 内的 nginx:alpine 容器无法写入 pid 文件（内核限制），故使用宿主机 Nginx
- **端口分配**：博客 8002，简历 8001，避免与宿主机服务冲突
- **静态文件**：通过 whitenoise 中间件 + Nginx 反向代理提供

## 维护命令

```bash
cd /root/zygeli
docker compose ps            # 查看容器状态
docker compose logs -f       # 查看日志
docker compose restart 服务名 # 重启单个服务
docker compose up -d        # 启动/更新所有服务
certbot renew               # 手动续期 SSL 证书
```

## 许可证

本项目基于 [GNU General Public License v3.0](LICENSE)（GPL v3.0）发布。

你可以自由使用、复制、修改和再分发本项目，但任何修改后的版本或衍生作品也必须以 GPL v3.0 许可发布，并保留版权声明。完整许可条款见 [LICENSE](LICENSE) 文件。

© 张以勒 | 浙ICP备2025146025号
