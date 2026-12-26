"""Alembic 迁移环境配置."""

from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool
from sqlmodel import SQLModel

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import settings

# 导入所有 model 以便 SQLModel.metadata 包含全部表
from app import models  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 注入数据库链接
config.set_main_option("sqlalchemy.url", str(settings.DATABASE_URI))

target_metadata = SQLModel.metadata

# 只允许 alembic 管理的表名集合：仅包含 app/models 中显式定义的表
# 其他存量表（历史遗留 / 跨项目共用）一律忽略，避免被 autogenerate 误判为应删除
MANAGED_TABLES = set(target_metadata.tables.keys())


def include_object(object_, name, type_, reflected, compare_to):
    """Alembic autogenerate 过滤钩子.

    - 表对象：仅当表在 SQLModel.metadata 中已声明（即本项目管理的表）时才参与对比，
      其余表视为外部表，跳过 (不会被 drop)。
    - 索引/约束等子对象：若所属表不在管理范围内，则一并忽略。
    """
    if type_ == "table":
        return name in MANAGED_TABLES
    # 非表对象：通过其归属表过滤
    parent_table = getattr(object_, "table", None)
    return not (parent_table is not None and parent_table.name not in MANAGED_TABLES)


def run_migrations_offline() -> None:
    """离线模式运行迁移."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        include_object=include_object,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在线模式运行迁移."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            include_object=include_object,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
