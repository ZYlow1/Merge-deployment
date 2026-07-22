# 合并上云 — 部署指南（修复版）

## 一键部署

```bash
# 1. 打包项目（本机 Git Bash 运行）
cd "D:/.py项目/合并上云"
tar --exclude='*.pyc' --exclude='__pycache__' --exclude='.venv' --exclude='.reasonix' -czf deploy.tar.gz resume blog docker-compose.yml .env docs/ deploy_on_server.sh
scp deploy.tar.gz root@112.124.61.41:/root/

# 2. SSH 登录服务器
ssh root@112.124.61.41

# 3. 解压并运行部署脚本
mkdir -p /root/zygeli && cd /root/zygeli
tar xzf /root/deploy.tar.gz
bash deploy_on_server.sh
```

## 手动分步部署

### 安装 Docker
```bash
yum install -y yum-utils
yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
systemctl start docker && systemctl enable docker
```

### 启动服务
```bash
cd /root/zygeli
docker compose up -d mysql
sleep 15
docker compose up -d blog resume
docker compose ps
```

### 配置宿主机 Nginx

详见 `nginx/nginx.conf` 参考配置。关键点：
- 避免使用 Docker 内的 nginx 容器（CentOS 7 内核有 pid 写入权限问题）
- 博客端口用 8002（避免与宿主机其他服务冲突）
- 静态文件通过 Nginx 反向代理到后端（whitenoise 提供）
- 媒体文件直接通过 Nginx 从文件系统读取

### 获取 SSL 证书
```bash
certbot certonly --webroot -w /var/www/html -d zygeli.cn --email your@email.com --agree-tos --no-eff-email
```

### 旧数据迁移
```bash
# 导出旧数据
systemctl stop mysqld
/www/server/mysql/bin/mysqld_safe --skip-grant-tables &
/www/server/mysql/bin/mysqldump -u root -S /tmp/mysql.sock personal_blog_db > /root/blog_data.sql

# 导入到 Docker MySQL
cd /root/zygeli
docker compose exec -T mysql mysql -u root -p"${MYSQL_ROOT_PASSWORD}" blog < /root/blog_data.sql

# 恢复旧 MySQL
killall mysqld_safe 2>/dev/null
systemctl restart mysqld
```

### 媒体文件处理
```bash
# 从旧项目复制或从本地上传
cd "D:/.py项目/合并上云"
tar -czf blog_media.tar.gz -C blog/media .
scp blog_media.tar.gz root@112.124.61.41:/var/www/html/

# 在服务器上解压
cd /var/www/html
mkdir -p media
tar xzf blog_media.tar.gz -C media/
```

## 已知问题 & 解决方案

### ⚠️ Nginx 无法在 Docker 内运行
**问题**：CentOS 7 内核过旧，nginx:alpine 容器内无法写入 pid 文件
**解决**：使用宿主机 Nginx 反向代理到 Docker 容器

### ⚠️ 端口冲突
**问题**：宿主机服务（MySQL、Nginx 等）可能占用 80/443/8000 端口
**解决**：博客用 8002 端口，简历用 8001 端口

### ⚠️ 静态文件 404
**问题**：Django 生产模式不提供静态文件
**解决**：通过 whitenoise 中间件提供，Nginx 反向代理

### ⚠️ 数据库密码
**问题**：宝塔面板的 MySQL 密码未知
**解决**：用 `--skip-grant-tables` 模式启动后导出

## 验证全部资源
```bash
for url in \
  "https://zygeli.cn/" \
  "https://zygeli.cn/static/style.css" \
  "https://zygeli.cn/static/certificates/matibei.png" \
  "https://zygeli.cn/blog/" \
  "https://zygeli.cn/blog/accounts/login/" \
  "https://zygeli.cn/static/css/bootstrap.min.css" \
  "https://zygeli.cn/media/posts/images/1.png" \
  "https://zygeli.cn/static/js/main.js"; do
  echo "$(curl -so /dev/null -w '%{http_code}') $url"
done
```
