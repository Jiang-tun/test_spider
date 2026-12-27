# DolphinScheduler 调度 Scrapy 爬虫

## 一、运行方式

当前项目将 FastAPI、Scrapy 和 Chromium 放在同一个 `app` 容器中：

- FastAPI 提供 `http://127.0.0.1:8000/api/v1`
- Scrapy 爬虫在容器内通过 API 写入 `products` 表
- DolphinScheduler Worker 在宿主机上直接通过 `docker compose exec` 执行 `scrapy crawl`

可用爬虫名称：

```text
amazon
ebay
```

## 二、部署前提

1. 服务器已安装并运行 Docker、Docker Compose；
2. 项目位于 `/root/test_spider`；
3. DolphinScheduler 已安装，且 Worker 能够执行宿主机 Shell；
4. DolphinScheduler Worker 用户有权限执行 Docker 命令。

检查 Docker 权限：

```bash
docker compose version
docker compose -f /root/test_spider/docker-compose.yml ps
```

如果提示 `permission denied`，将 Worker 用户加入 Docker 组：

```bash
sudo usermod -aG docker 用户名
```

然后重新登录 DolphinScheduler Worker 所在用户。

## 三、先手动验证

在服务器上分别执行：

```bash
docker compose exec -T app sh -lc \
  'cd /app/prod_spider && scrapy crawl amazon'
```

```bash
docker compose exec -T app sh -lc \
  'cd /app/prod_spider && scrapy crawl ebay'
```

执行成功后，可通过接口查看数据：

```bash
curl http://127.0.0.1:8000/api/v1/products
```

## 四、DolphinScheduler 创建任务

### 1. 创建项目

登录 DolphinScheduler Web UI：

```text
http://服务器公网IP:12345/dolphinscheduler/ui
```

进入“项目管理”，创建或打开项目。

### 2. 创建工作流

进入“工作流定义”：

1. 点击“创建工作流”；
2. 从左侧拖入一个 **Shell 任务**；
3. 任务名称填写 `scrapy_amazon`；
4. 脚本填写：

```bash
docker compose -f /root/test_spider/docker-compose.yml exec -T app sh -lc \
  'cd /app/prod_spider && scrapy crawl amazon'
```

### 3. 配置任务

建议配置：

- 超时时间：`10` 分钟；
- 失败重试次数：`1`；
- 失败策略：根据业务选择“终止”或“继续”；
- Worker 分组：选择能够访问 Docker 的 Worker。

### 4. 保存并上线

保存工作流后点击“上线”，否则不会执行。

### 5. 配置定时调度

点击工作流的“定时”：

1. 创建定时规则；
2. 选择执行时间，例如每天 08:00；
3. 设置失败策略；
4. 保存并上线定时任务。

## 五、创建 eBay 任务

复制一个 Shell 任务，名称填写 `scrapy_ebay`，脚本改为：

```bash
docker compose -f /root/test_spider/docker-compose.yml exec -T app sh -lc \
  'cd /app/prod_spider && scrapy crawl ebay'
```

也可以在一个工作流中串联两个 Shell 任务：

```text
scrapy_amazon -> scrapy_ebay
```

## 六、查看执行结果

### DolphinScheduler 日志

进入“工作流实例” → 点击实例 → 点击任务节点 → 查看“日志”。

### 服务器实时日志

```bash
docker compose -f /root/test_spider/docker-compose.yml logs -f app
```

### 查询爬取结果

```bash
curl http://127.0.0.1:8000/api/v1/products
```

## 七、常见问题

### 1. `permission denied` 或无法访问 Docker

确认 DolphinScheduler Worker 用户已加入 `docker` 组，并重新登录：

```bash
sudo usermod -aG docker 用户名
```

### 2. 找不到 `scrapy` 命令

必须通过 `docker compose exec -T app` 在应用容器内执行，不能直接在宿主机执行 `scrapy crawl`，除非宿主机单独安装了 Python、Scrapy 和 Chromium。

### 3. 爬虫执行成功但 API 无法访问

确认 FastAPI 容器正在运行：

```bash
docker compose -f /root/test_spider/docker-compose.yml ps
curl http://127.0.0.1:8000/api/v1/health
```

### 4. Chromium 启动失败或崩溃

确认 Compose 中保留：

```yaml
shm_size: 2gb
```

并使用包含 Chromium 的最新镜像重新构建：

```bash
docker compose -f /root/test_spider/docker-compose.yml up -d --build
```

### 5. DolphinScheduler 本身运行在 Docker 中

此时 Worker 容器默认无法访问宿主机 Docker。可选择：

- 将 DolphinScheduler 部署在宿主机；
- 给 Worker 容器挂载 `/var/run/docker.sock` 和项目目录；
- 或后续为 FastAPI 增加触发爬虫的 HTTP 接口，DolphinScheduler 改用 HTTP 任务。
