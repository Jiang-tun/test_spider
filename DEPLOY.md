# spider-api 部署操作笔记

本文记录从本地 Windows 项目推送到 Linux 服务器，并使用 Docker Compose 启动 FastAPI + MySQL 的完整流程。

## 一、环境说明

### 本地环境

- 操作系统：Windows
- 项目路径：`F:\python\Jtun\Scrapy工程\TestSpider\spider-api`
- Git 仓库：`https://github.com/Jiang-tun/test_spider.git`

### 服务器环境

- 系统：TencentOS
- Docker：已安装
- 项目路径：`/root/test_spider`
- 应用端口：`8000`
- 数据库：Docker 容器中的 MySQL 8.4

> 本文中标注“本地”的命令在 Windows PowerShell 中执行；其他命令默认在服务器中执行。

## 二、本地提交并推送代码

进入项目目录：

```powershell
cd "F:\python\Jtun\Scrapy工程\TestSpider\spider-api"
```

检查分支和远程仓库：

```powershell
git status
git branch
git remote -v
```

如果当前分支是 `master`，但远程仓库使用 `main`：

```powershell
git branch -M main
```

提交并推送：

```powershell
git add .
git commit -m "部署配置更新"
git push -u origin main
```

如果提示 `src refspec main does not match any`，通常表示本地还没有任何提交：

```powershell
git add .
git commit -m "Initial commit"
git branch -M main
git push -u origin main
```

## 三、服务器安装 Docker

先检查 Docker 是否已经安装：

```bash
docker -v
systemctl status docker
```

如果服务器是 CentOS/TencentOS/RHEL 系列：

```bash
sudo yum install -y yum-utils
sudo yum install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
docker -v
```

当前用户不想每次输入 `sudo` 时：

```bash
sudo usermod -aG docker "$USER"
```

重新登录服务器后生效。

## 四、服务器获取项目

### 方式一：Git 拉取

```bash
cd /root
git clone https://github.com/Jiang-tun/test_spider.git
cd /root/test_spider
ls -la
```

项目根目录应直接包含：

```text
Dockerfile
docker-compose.yml
docker-compose.env.example
app/
prod_spider/
pyproject.toml
uv.lock
```

注意：仓库根目录就是项目根目录，不是 `/root/test_spider/spider-api`。

如果提示 `git: command not found`：

```bash
sudo yum install -y git
```

如果提示 `SSL_ERROR_SYSCALL`、`Empty reply from server` 或 `RPC failed`，说明服务器访问 GitHub 网络不稳定。可以配置代理后重试：

```bash
git config --global http.proxy http://代理地址:端口
git config --global https.proxy http://代理地址:端口
git clone https://github.com/Jiang-tun/test_spider.git
```

没有代理时，直接使用 `scp` 上传项目：

```powershell
scp -r "F:\python\Jtun\Scrapy工程\TestSpider\spider-api" root@服务器公网IP:/root/
```

上传后服务器路径为 `/root/spider-api`，需要相应修改后续命令中的目录。

## 五、配置环境变量

创建 `.env`：

```bash
cd /root/test_spider
cp docker-compose.env.example .env
vi .env
```

`vi` 操作方式：

- 按 `i` 进入编辑模式；
- 修改完成后按 `Esc`；
- 输入 `:wq` 保存退出；
- 输入 `:q!` 不保存退出。

至少配置以下内容：

```bash
MYSQL_ROOT_PASSWORD=请替换为复杂密码
MYSQL_DATABASE=spider_api
MYSQL_USER=spider
MYSQL_PASSWORD=请替换为复杂密码
APP_PORT=8000

UV_IMAGE=ghcr.m.daocloud.io/astral-sh/uv:python3.12-bookworm-slim
UV_INDEX_URL=https://mirrors.cloud.tencent.com/pypi/simple
PYTHON_IMAGE=docker.m.daocloud.io/library/python:3.12-slim-bookworm
APT_MIRROR=mirrors.cloud.tencent.com
```

这些镜像源分别用于：

| 用途 | 地址 |
|---|---|
| GitHub 容器镜像加速 | `ghcr.m.daocloud.io` |
| Docker Hub 镜像加速 | `docker.m.daocloud.io` |
| Python 依赖下载 | `https://mirrors.cloud.tencent.com/pypi/simple` |
| Debian 系统包下载 | `mirrors.cloud.tencent.com` |

检查配置：

```bash
grep -E '^(MYSQL_|UV_|PYTHON_IMAGE|APT_MIRROR|APP_PORT)' .env
```

确认 `uv.lock` 使用国内源：

```bash
grep -m 1 'registry' uv.lock
```

正常输出：

```text
source = { registry = "https://mirrors.cloud.tencent.com/pypi/simple" }
```

## 六、构建并启动

构建镜像：

```bash
cd /root/test_spider
docker compose build --no-cache app
```

启动服务：

```bash
docker compose up -d
```

查看服务状态：

```bash
docker compose ps
```

预期 `mysql` 和 `app` 都处于运行状态。

查看应用日志：

```bash
docker compose logs -f app
```

看到类似以下内容后按 `Ctrl+C` 退出：

```text
Application startup complete
```

## 七、验证部署

### 1. 本机接口检查

```bash
curl http://127.0.0.1:8000/api/v1/health
```

成功输出：

```json
{"status":"ok","app":"spider-api","env":"production","database":"up"}
```

### 2. 检查 MySQL 数据库

查看数据库：

```bash
docker compose exec mysql sh -lc \
  'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "SHOW DATABASES;"'
```

查看表：

```bash
docker compose exec mysql sh -lc \
  'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -e "USE spider_api; SHOW TABLES;"'
```

应用启动时会执行 `init_db()` 创建表。项目目前没有 Alembic 迁移文件，因此首次启动需要依赖该初始化步骤。

### 3. 外部访问

在腾讯云控制台的安全组中放行 TCP `8000` 端口，然后访问：

```text
http://服务器公网IP:8000/api/v1/docs
```

健康检查地址：

```text
http://服务器公网IP:8000/api/v1/health
```

## 八、后续更新代码

### 使用 Git

本地：

```powershell
git add .
git commit -m "更新项目代码"
git push
```

服务器：

```bash
cd /root/test_spider
git pull
docker compose up -d --build
```

### 不使用 Git

本地直接上传：

```powershell
scp -r "F:\python\Jtun\Scrapy工程\TestSpider\spider-api" root@服务器公网IP:/root/test_spider/
```

服务器重新构建：

```bash
cd /root/test_spider
docker compose up -d --build
```

## 九、常见问题

### 1. `Dockerfile: no such file or directory`

构建目录错误。执行：

```bash
cd /root/test_spider
ls Dockerfile
docker compose build --no-cache app
```

### 2. `git clone` 报 SSL/RPC 错误

服务器访问 GitHub 网络不稳定。可配置 Git 代理，或从 Windows 使用 `scp` 直接上传。

### 3. `uv sync` 很慢或失败

检查锁文件和构建参数：

```bash
grep -m 1 'registry' uv.lock
grep -E '^(UV_IMAGE|UV_INDEX_URL|PYTHON_IMAGE|APT_MIRROR)' .env
docker compose build --no-cache app
```

正常情况下 `uv.lock` 中所有依赖都指向：

```text
https://mirrors.cloud.tencent.com/pypi/simple
```

### 4. 数据库显示 `down`

查看应用日志：

```bash
docker compose logs -f app
```

检查 `.env` 中的 MySQL 配置：

```bash
grep -E '^MYSQL_' .env
```

确认 MySQL 容器状态：

```bash
docker compose ps
docker compose logs -f mysql
```

### 5. 修改了 MySQL 密码但没有生效

MySQL 数据卷只在第一次创建时读取 `MYSQL_*` 配置。没有重要数据时可以重置：

```bash
docker compose down -v
docker compose up -d
```

`down -v` 会删除 MySQL 数据卷，已有数据时不要执行。

### 6. 本机健康检查正常，但外网无法访问

检查腾讯云安全组是否放行 TCP `8000`，并确认 `.env` 中：

```bash
APP_PORT=8000
```

## 十、常用运维命令

```bash
cd /root/test_spider

docker compose ps
docker compose logs -f app
docker compose logs -f mysql
docker compose restart app
docker compose restart mysql
docker compose down
docker compose up -d
docker compose up -d --build
```
