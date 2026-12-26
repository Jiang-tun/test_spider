# spider-api

> 爬虫数据API
> 由 [fastapp-cli](https://pypi.org/project/fastapp-cli/) v0.4.0 生成于 2026，作者：Jiang-tun

FastAPI + SQLModel 工程模板，含分层架构、统一响应 / 异常 / TraceID / 日志、分页 CRUD、Alembic 迁移与完整测试。

## 快速开始

```bash
uv sync --group dev
make dev        # 或 uv run uvicorn app.main:app --reload
```

- 接口文档：http://localhost:8000/api/v1/docs
- 健康检查：http://localhost:8000/api/v1/health

## 降级行为说明

| 组件 | 默认 | 缺席时行为 |
|---|---|---|
| MySQL | `.env` 中配置 | 启动不阻塞，`/api/v1/health` 返回 `database: "down"`，数据接口统一返回 500 |


生产环境只需在 `.env` 配置真实 MySQL / Redis 地址，无需改代码。

## 常用命令

```bash
make dev          # 本地开发启动（热重载）
make test         # 运行测试（sqlite 内存库，无需 MySQL）
make lint         # ruff + mypy
make format       # ruff 格式化
make migrate      # alembic upgrade head
make revision m="add xxx"   # 生成迁移脚本
```

## Docker 部署

服务器安装 Docker 后，无需单独安装 MySQL：

```bash
cd spider-api
cp docker-compose.env.example .env
# 编辑 .env，修改 MySQL 密码
docker compose up -d --build
```

服务地址：`http://服务器IP:8000/api/v1/docs`

## 目录结构

```text
app/
├── main.py            # 工厂函数 create_app + lifespan（DB/redis 探测降级）
├── core/              # 配置、数据库、日志、异常、中间件、Celery
├── api/
│   ├── deps.py        # DBSession / CurrentUser（认证占位）
│   └── v1/endpoints/  # health / items（分页 CRUD 示例）
├── models/            # SQLModel 模型（建模参考 docs/SQLModel定义示例.md）
├── schemas/           # Pydantic Schema（统一响应、过滤器）
├── crud/              # CRUD 泛型基类 + 业务实现
├── services/          # Service 层
├── tasks/             # Celery 任务
└── utils/             # 工具扩展位
```

## 扩展指南

> AI Agent / 新成员开发前请先阅读 [docs/agent_guide.md](docs/agent_guide.md)——包含架构说明、核心方法清单（优先复用）、标准开发流程与编码规范。

1. **新增业务域**：仿照 `item` 五件套（model / schema / crud / service / endpoint），在 `models/__init__.py` 注册新模型，在 `api/v1/router.py` 挂载新路由；
2. **生成迁移**：`make revision m="add xxx table"` 后检查 `alembic/versions/`，再 `make migrate`；
3. **接入真实认证**：替换 `app/api/deps.py::get_current_user` 的占位实现；

