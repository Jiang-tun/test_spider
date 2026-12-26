"""SQLModel 基类，定义公共字段."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import PlainSerializer
from sqlalchemy import DateTime, func
from sqlmodel import Field, SQLModel

# 定义一个可复用的序列化类型
FormattedDatetime = Annotated[
    datetime | None,
    PlainSerializer(
        lambda v: v.strftime("%Y-%m-%d %H:%M:%S") if v else None,
        return_type=str,
        when_used="json",  # 仅 JSON 序列化时生效；数据库仍存 datetime
    ),
]


def utcnow() -> datetime:
    """获取当前本地时间."""
    return datetime.now()


class TimestampMixin(SQLModel):
    """公共时间戳字段.

    - create_time: 创建时间，数据库自动生成
    - update_time: 更新时间，每次更新自动刷新

    这里使用 ``sa_type`` + ``sa_column_kwargs`` 的方式声明列参数，
    每个继承此 Mixin 的表都会生成独立的 Column 实例，避免 SQLAlchemy
    `Column already assigned to Table` 报错. PyCharm 的误报用 # type: ignore
    """

    create_time: FormattedDatetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),  # type: ignore
        sa_column_kwargs={
            "server_default": func.now(),
        },
    )
    update_time: FormattedDatetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),  # type: ignore
        sa_column_kwargs={
            "server_default": func.now(),
            "onupdate": func.now(),
        },
    )


class IDMixin(SQLModel):
    """主键字段."""

    id: int = Field(..., primary_key=True, index=True)
