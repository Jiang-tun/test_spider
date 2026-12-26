"""应用配置管理.

基于 pydantic-settings 的统一配置中心，支持从环境变量 / .env 文件读取.

多环境配置加载顺序（后者覆盖前者）:
    1. .env                  公共默认配置（入库 git）
    2. .env.{APP_ENV}        当前环境差异配置（development / production / test）
    3. 真实的系统环境变量       优先级最高

APP_ENV 的来源（按优先级从高到低）:
    - 系统环境变量 APP_ENV
    - .env 文件中显式声明的 APP_ENV
    - 默认值 "development"
"""

from __future__ import annotations

import os
from typing import Literal

from pydantic import MySQLDsn, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 先从系统环境变量确定当前环境；.env 文件中的值无法用于决定加载哪个文件，
# 所以这一步只读系统变量，未设置时退回默认 development。
_APP_ENV = os.getenv("APP_ENV", "development")


class Settings(BaseSettings):
    """应用配置.

    所有环境变量均通过该类集中管理，避免散落在各处.
    """

    model_config = SettingsConfigDict(env_file=[".env", f".env.{_APP_ENV}"], extra="ignore")

    # ========== App ==========
    APP_NAME: str = "spider-api"
    APP_ENV: Literal["development", "production", "test"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    # CORS 配置
    ALLOWED_ORIGINS: list[str] = ["*"]

    # ========== Security ==========
    # 认证占位：非生产环境直接返回该用户；生产环境需接入真实认证（见 app/api/deps.py）
    MOCK_USER: str = "dev"

    # ========== Server ==========
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # ========== Database (MySQL) ==========
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = ""
    MYSQL_PASSWORD: str = ""
    MYSQL_DB: str = ""
    DATABASE_URI: str | None = None

    @field_validator("DATABASE_URI", mode="before")
    @classmethod
    def assemble_db_uri(cls, v: str | None, info: ValidationInfo) -> str:
        """当未显式指定 DATABASE_URI 时，自动拼装 MySQL 链接."""
        if isinstance(v, str) and v:
            return v
        values = info.data
        dsn = MySQLDsn.build(
            scheme="mysql+pymysql",
            username=values.get("MYSQL_USER"),
            password=values.get("MYSQL_PASSWORD"),
            host=values.get("MYSQL_HOST", ""),
            port=values.get("MYSQL_PORT"),
            path=values.get("MYSQL_DB") or "",
            query="charset=utf8mb4",
        )
        return str(dsn)

    SQL_ECHO: bool = False
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20



    @property
    def is_production(self) -> bool:
        """是否为生产环境."""
        return self.APP_ENV == "production"

    @property
    def is_test(self) -> bool:
        """是否为测试环境."""
        return self.APP_ENV == "test"


settings = Settings()
