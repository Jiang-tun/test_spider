.PHONY: sync dev test lint format migrate revision

# 安装依赖（含 dev 组）
sync:
	uv sync --group dev

# 本地开发启动（热重载）
dev:
	uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# 运行测试
test:
	uv run pytest

# 代码检查（lint + 类型检查）
lint:
	uv run ruff check .
	uv run mypy app

# 代码格式化
format:
	uv run ruff check --fix .
	uv run ruff format .

# 执行数据库迁移
migrate:
	uv run alembic upgrade head

# 生成迁移脚本：make revision m="add xxx table"
revision:
	uv run alembic revision --autogenerate -m "$(m)"
