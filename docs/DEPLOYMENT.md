# 部署文档

## 环境要求

- Python 3.11+
- PostgreSQL 15+ (生产环境)
- Nginx (可选，用于反向代理)
- Docker & Docker Compose (容器化部署)

## 部署方式

### 1. 直接部署 (Linux)

#### 1.1 安装依赖

```bash
# 创建用户
sudo useradd -m -s /bin/bash telematics

# 切换用户
sudo su - telematics

# 克隆代码
git clone <repository-url> /opt/overseas-telematics-backend
cd /opt/overseas-telematics-backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

#### 1.2 配置环境变量

```bash
# 复制配置模板
cp .env.example .env

# 编辑配置
vim .env
```

关键配置项：

```ini
# 应用配置
APP_ENV=production
APP_PORT=8000

# 数据库配置
DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/telematics

# Harbor配置
HARBOR_TOKEN=your-secure-token-here
HARBOR_LATEST_JSON_PATH=/data01/data/harbor/latest.json

# 功能开关
ENABLE_MOCK_DATA=false
ENABLE_DEBUG_API=false
```

#### 1.3 创建日志目录

```bash
sudo mkdir -p /var/log/telematics
sudo chown telematics:telematics /var/log/telematics
```

#### 1.4 配置 Systemd 服务

```bash
# 复制服务配置
sudo cp deploy/systemd.service /etc/systemd/system/telematics-backend.service

# 重载 systemd
sudo systemctl daemon-reload

# 启动服务
sudo systemctl enable telematics-backend
sudo systemctl start telematics-backend

# 查看状态
sudo systemctl status telematics-backend
```

#### 1.5 配置 Nginx

```bash
# 复制配置
sudo cp deploy/nginx.conf /etc/nginx/sites-available/telematics-backend

# 创建软链接
sudo ln -s /etc/nginx/sites-available/telematics-backend /etc/nginx/sites-enabled/

# 测试配置
sudo nginx -t

# 重载 Nginx
sudo systemctl reload nginx
```

### 2. Docker 部署

#### 2.1 构建镜像

```bash
cd deploy
docker-compose build
```

#### 2.2 启动服务

```bash
# 创建 .env 文件
cp ../.env.example .env
vim .env

# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f backend
```

#### 2.3 管理命令

```bash
# 停止服务
docker-compose down

# 重启服务
docker-compose restart backend

# 查看状态
docker-compose ps

# 进入容器
docker-compose exec backend bash
```

### 3. 数据库初始化

#### 3.1 创建数据库

```bash
# PostgreSQL
sudo -u postgres psql
CREATE DATABASE telematics;
CREATE USER telematics WITH PASSWORD 'your-password';
GRANT ALL PRIVILEGES ON DATABASE telematics TO telematics;
```

#### 3.2 初始化表结构

首次启动时会自动创建表结构。

### 4. 健康检查

```bash
# 检查服务状态
curl http://localhost:8000/api/health

# 检查数据库连接
curl http://localhost:8000/api/v1/health/ready

# 检查数据源状态
curl http://localhost:8000/api/v1/datasources
```

## 监控和日志

### 日志位置

- 应用日志: `/var/log/telematics/app.log`
- Nginx 访问日志: `/var/log/nginx/telematics_access.log`
- Nginx 错误日志: `/var/log/nginx/telematics_error.log`

### 日志轮转

创建 `/etc/logrotate.d/telematics`:

```
/var/log/telematics/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 telematics telematics
    sharedscripts
    postrotate
        systemctl reload telematics-backend > /dev/null 2>&1 || true
    endscript
}
```

## 安全建议

1. **Token 管理**
   - 不要在代码中硬编码 Token
   - 定期更换 Token
   - 使用强随机 Token

2. **网络安全**
   - 使用 HTTPS
   - 配置防火墙规则
   - 限制访问 IP

3. **数据库安全**
   - 使用强密码
   - 限制数据库访问 IP
   - 定期备份

## 故障排查

### 服务无法启动

```bash
# 查看详细日志
journalctl -u telematics-backend -n 100

# 检查端口占用
netstat -tlnp | grep 8000

# 检查配置
cat .env
```

### 数据库连接失败

```bash
# 测试数据库连接
psql -h localhost -U telematics -d telematics

# 检查数据库状态
sudo systemctl status postgresql
```

### Harbor 数据未更新

```bash
# 检查数据源状态
curl http://localhost:8000/api/v1/datasources/harbor

# 检查文件权限
ls -la /data01/data/harbor/latest.json

# 手动触发采集
curl -X POST http://localhost:8000/api/v1/collector/harbor \
  -H "X-Harbor-Token: your-token" \
  -H "Content-Type: application/json" \
  -d @test_data.json
```

## 备份和恢复

### 数据库备份

```bash
# 备份
pg_dump -U telematics telematics > backup_$(date +%Y%m%d).sql

# 恢复
psql -U telematics telematics < backup_20260609.sql
```

### 配置备份

```bash
# 备份配置和代码
tar -czvf telematics_backup_$(date +%Y%m%d).tar.gz \
  /opt/overseas-telematics-backend/.env \
  /opt/overseas-telematics-backend/deploy/
```
