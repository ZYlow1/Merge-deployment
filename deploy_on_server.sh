#!/bin/bash
# ========================================
# 合并上云 — 一键部署脚本（修复版 v2）
# 在服务器上运行：bash deploy_on_server.sh
# ========================================
set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "=========================================="
echo "  合并上云 — 服务器部署脚本 v2"
echo "  目标: zygeli.cn + zygeli.cn/blog"
echo "=========================================="

# 配置
DOMAIN="zygeli.cn"
BLOG_PORT=8002
RESUME_PORT=8001
PROJECT_DIR="/root/zygeli"

# --- 步骤 1: 安装 Docker ---
echo -e "\n${YELLOW}[1/7] 安装 Docker...${NC}"
if ! command -v docker &> /dev/null; then
    yum install -y yum-utils
    yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
    yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
    systemctl start docker
    systemctl enable docker
    echo -e "${GREEN}Docker 安装完成${NC}"
else
    echo -e "${GREEN}Docker 已安装，跳过${NC}"
fi

cd "$PROJECT_DIR"

# --- 步骤 2: 停止冲突服务 ---
echo -e "\n${YELLOW}[2/7] 停止占用端口的服务...${NC}"
systemctl stop nginx 2>/dev/null || true
# 释放端口
for p in 80 443 $BLOG_PORT $RESUME_PORT; do
    fuser -k ${p}/tcp 2>/dev/null || true
done
echo -e "${GREEN}端口已清理${NC}"

# --- 步骤 3: 启动 Docker 服务 ---
echo -e "\n${YELLOW}[3/7] 启动 Docker 服务...${NC}"
docker compose up -d mysql
echo "等待 MySQL 就绪..."
sleep 15
docker compose up -d blog resume
sleep 5
docker compose ps
echo -e "${GREEN}Docker 服务就绪${NC}"

# --- 步骤 4: 配置宿主机 Nginx ---
echo -e "\n${YELLOW}[4/7] 配置 Nginx...${NC}"
# 检测 Nginx 配置目录
if [ -d "/www/server/panel/vhost/nginx" ]; then
    NGINX_DIR="/www/server/panel/vhost/nginx"
elif [ -d "/etc/nginx/conf.d" ]; then
    NGINX_DIR="/etc/nginx/conf.d"
else
    NGINX_DIR="/etc/nginx/conf.d"
    mkdir -p $NGINX_DIR
fi
echo "Nginx 配置目录: $NGINX_DIR"

# 删除旧的冲突配置
rm -f $NGINX_DIR/zygeli.cn.conf 2>/dev/null
rm -f $NGINX_DIR/python_django_blog.conf 2>/dev/null

cat > $NGINX_DIR/zygeli.conf << NGINXEOF
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;
    return 301 https://\$host\$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name $DOMAIN www.$DOMAIN;

    ssl_certificate /etc/letsencrypt/live/$DOMAIN/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/$DOMAIN/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    # 媒体文件 - 直接从文件系统提供
    location /media/ {
        root /var/www/html/;
    }

    # 博客
    location /blog/static/ { proxy_pass http://127.0.0.1:$BLOG_PORT/static/; }
    location /blog/ { proxy_pass http://127.0.0.1:$BLOG_PORT/; proxy_set_header Host \$host; proxy_set_header X-Real-IP \$remote_addr; proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for; proxy_set_header X-Forwarded-Proto \$scheme; }

    # 简历静态
    location = /static/style.css { proxy_pass http://127.0.0.1:$RESUME_PORT/static/style.css; }
    location /static/certificates/ { proxy_pass http://127.0.0.1:$RESUME_PORT/static/; }
    location /static/ { proxy_pass http://127.0.0.1:$BLOG_PORT/static/; }

    # 简历
    location / { proxy_pass http://127.0.0.1:$RESUME_PORT; proxy_set_header Host \$host; proxy_set_header X-Real-IP \$remote_addr; proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for; proxy_set_header X-Forwarded-Proto \$scheme; }
}
NGINXEOF

systemctl restart nginx 2>/dev/null || service nginx restart 2>/dev/null || nginx -s reload 2>/dev/null || echo -e "${YELLOW}请手动重启 Nginx${NC}"
echo -e "${GREEN}Nginx 配置完成${NC}"

# --- 步骤 5: 部署媒体文件 ---
echo -e "\n${YELLOW}[5/7] 部署媒体文件...${NC}"
# 从旧的 django_blog 项目复制
if [ -d "/root/django_blog/media" ]; then
    mkdir -p /var/www/html/media
    cp -r /root/django_blog/media/* /var/www/html/media/ 2>/dev/null
    echo -e "${GREEN}媒体文件已复制${NC}"
elif [ -d "$PROJECT_DIR/blog/media" ] && [ "$(ls -A $PROJECT_DIR/blog/media/posts 2>/dev/null)" ]; then
    mkdir -p /var/www/html/media
    cp -r $PROJECT_DIR/blog/media/* /var/www/html/media/ 2>/dev/null
    echo -e "${GREEN}媒体文件已复制（项目目录）${NC}"
else
    echo -e "${YELLOW}未找到媒体文件，跳过${NC}"
fi

# --- 步骤 6: 获取 SSL 证书 ---
echo -e "\n${YELLOW}[6/7] 获取 SSL 证书...${NC}"
if [ ! -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]; then
    read -p "请输入邮箱地址（用于 Let's Encrypt）: " EMAIL
    certbot certonly --webroot -w /var/www/html \
        -d $DOMAIN \
        --email "$EMAIL" \
        --agree-tos --no-eff-email --non-interactive 2>/dev/null || \
    certbot certonly --webroot -w /var/www/html \
        -d $DOMAIN \
        --email "$EMAIL" \
        --agree-tos --no-eff-email
    echo -e "${GREEN}SSL 证书获取完成${NC}"
else
    echo -e "${GREEN}SSL 证书已存在，跳过${NC}"
fi

# --- 步骤 7: 设置证书自动续期 ---
echo -e "\n${YELLOW}[7/7] 设置自动续期...${NC}"
echo "0 3 * * * root certbot renew --quiet && systemctl reload nginx" > /etc/cron.d/certbot-renew
chmod 644 /etc/cron.d/certbot-renew
echo -e "${GREEN}证书自动续期已设置${NC}"

# --- 完成 ---
echo -e "\n=========================================="
echo -e "${GREEN}✅ 部署完成！${NC}"
echo "=========================================="
echo ""
echo "简历: https://$DOMAIN"
echo "博客: https://$DOMAIN/blog"
echo ""
echo "管理维护:"
echo "  查看状态: cd $PROJECT_DIR && docker compose ps"
echo "  查看日志: cd $PROJECT_DIR && docker compose logs -f"
echo ""
echo "数据迁移（如有旧数据库）:"
echo "  systemctl stop mysqld"
echo "  mysqld_safe --skip-grant-tables &"
echo "  mysqldump -u root personal_blog_db > /root/blog_data.sql"
echo "  cd $PROJECT_DIR && docker compose exec -T mysql mysql blog < /root/blog_data.sql"
echo "=========================================="
