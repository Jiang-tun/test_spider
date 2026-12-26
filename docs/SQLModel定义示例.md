# SQLModel 定义模型的经典示例

## 1. 基础模型

```python
from sqlmodel import SQLModel, Field


class Hero(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    secret_name: str
    age: int | None = Field(default=None, index=True)
```

**要点**：

- `table=True` 才会建表；没有则只是 Pydantic 模型
- `id: int | None` + `default=None` 是自增主键的标准写法

---

## 2. 字段约束与索引

```python
from sqlmodel import SQLModel, Field


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(min_length=3, max_length=32, unique=True, index=True)
    email: str = Field(unique=True, index=True)
    age: int = Field(ge=0, le=150)
    bio: str | None = Field(default=None, max_length=500)
    is_active: bool = Field(default=True)
```

---

## 3. 时间戳与默认值

```python
from datetime import datetime, timezone
from sqlalchemy import DateTime, func
from sqlmodel import SQLModel, Field


def utcnow():
    return datetime.now(tz=timezone.utc)


class Article(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    # Python 端默认值
    created_at: datetime = Field(default_factory=utcnow)
    # 数据库端默认值 + 自动更新
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={"onupdate": func.now()},
    )
```

---

## 4. 枚举字段

```python
from enum import Enum
from sqlmodel import SQLModel, Field


class Status(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class Post(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    status: Status = Field(default=Status.DRAFT, index=True)
```

---

## 5. 一对多关系

```python
from sqlmodel import SQLModel, Field, Relationship


class Team(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)

    heroes: list["Hero"] = Relationship(back_populates="team")


class Hero(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    team_id: int | None = Field(default=None, foreign_key="team.id", index=True)

    team: Team | None = Relationship(back_populates="heroes")
```

**使用**：

```python
team = Team(name="Avengers", heroes=[Hero(name="Iron Man")])
session.add(team)
session.commit()
```

---

## 6. 多对多关系（需关联表）

```python
from sqlmodel import SQLModel, Field, Relationship


class HeroTeamLink(SQLModel, table=True):
    hero_id: int | None = Field(default=None, foreign_key="hero.id", primary_key=True)
    team_id: int | None = Field(default=None, foreign_key="team.id", primary_key=True)
    # 可加额外字段
    joined_at: datetime = Field(default_factory=utcnow)


class Team(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    heroes: list["Hero"] = Relationship(back_populates="teams", link_model=HeroTeamLink)


class Hero(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    teams: list[Team] = Relationship(back_populates="heroes", link_model=HeroTeamLink)
```

---

## 7. Mixin 组合（推荐项目结构）

```python
from datetime import datetime
from sqlalchemy import DateTime, func
from sqlmodel import SQLModel, Field


class IDMixin(SQLModel):
    id: int | None = Field(default=None, primary_key=True, index=True)


class TimestampMixin(SQLModel):
    created_at: datetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={"server_default": func.now(), "nullable": False},
    )
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={
            "server_default": func.now(),
            "onupdate": func.now(),
            "nullable": False,
        },
    )


class SoftDeleteMixin(SQLModel):
    deleted_at: datetime | None = Field(default=None, index=True)


# 组合使用
class User(IDMixin, TimestampMixin, SoftDeleteMixin, table=True):
    username: str = Field(unique=True, index=True)
    email: str
```

---

## 8. 读写模型分离（API 最佳实践）

```python
# 共享基类（不建表）
class UserBase(SQLModel):
    username: str = Field(index=True)
    email: str
    age: int | None = None


# 数据库表
class User(UserBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    hashed_password: str  # 数据库独有


# 创建请求（API 输入）
class UserCreate(UserBase):
    password: str  # 明文密码，仅创建时


# 响应（API 输出，不含敏感字段）
class UserRead(UserBase):
    id: int


# 更新（字段全部可选）
class UserUpdate(SQLModel):
    username: str | None = None
    email: str | None = None
    age: int | None = None
    password: str | None = None
```

**FastAPI 中使用**：

```python
@app.post("/users/", response_model=UserRead)
def create_user(user: UserCreate, session: Session = Depends(get_session)):
    db_user = User.model_validate(user, update={"hashed_password": hash(user.password)})
    session.add(db_user)
    session.commit()
    session.refresh(db_user)
    return db_user
```

---

## 9. 复合索引与表参数

```python
from sqlalchemy import Index, UniqueConstraint
from sqlmodel import SQLModel, Field


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"
    __table_args__ = (
        UniqueConstraint("order_id", "product_id", name="uq_order_product"),
        Index("ix_order_product", "order_id", "product_id"),
    )

    id: int | None = Field(default=None, primary_key=True)
    order_id: int = Field(foreign_key="orders.id")
    product_id: int = Field(foreign_key="products.id")
    quantity: int
```

---

## 10. JSON 字段

```python
from sqlalchemy import JSON
from sqlmodel import SQLModel, Field


class Config(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    # 存储任意 JSON 数据
    data: dict = Field(default_factory=dict, sa_type=JSON)
    tags: list[str] = Field(default_factory=list, sa_type=JSON)
```

---

## 11. UUID 主键

```python
from uuid import UUID, uuid4
from sqlmodel import SQLModel, Field


class Session(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    token: str = Field(unique=True, index=True)
```

---

## 12. 自引用关系（树形结构）

```python
from sqlmodel import SQLModel, Field, Relationship


class Category(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str
    parent_id: int | None = Field(default=None, foreign_key="category.id")

    parent: "Category | None" = Relationship(
        back_populates="children",
        sa_relationship_kwargs={"remote_side": "Category.id"},
    )
    children: list["Category"] = Relationship(back_populates="parent")
```

## 全局配置 + 自定义类型（项目统一风格）

```python
from datetime import datetime
from typing import Annotated
from pydantic import PlainSerializer
from sqlalchemy import DateTime, func
from sqlmodel import SQLModel, Field

# 定义一个可复用的序列化类型
FormattedDatetime = Annotated[
    datetime,
    PlainSerializer(
        lambda v: v.strftime("%Y-%m-%d %H:%M:%S") if v else None,
        return_type=str,
        when_used="json",  # 仅 JSON 序列化时生效；数据库仍存 datetime
    ),
]


class TimestampMixin(SQLModel):
    created_at: FormattedDatetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={"server_default": func.now(), "nullable": False},
    )
    updated_at: FormattedDatetime = Field(
        default_factory=utcnow,
        sa_type=DateTime(timezone=True),
        sa_column_kwargs={
            "server_default": func.now(),
            "onupdate": func.now(),
            "nullable": False,
        },
    )
```

**优点**：

- 类型可复用，多个字段共用一条规则
- `when_used="json"` 保证只影响 JSON 输出，不影响数据库存取


## 使用 Pydantic 模型做 JSON 结构校验

```python
from pydantic import BaseModel
from sqlalchemy import JSON
from sqlmodel import SQLModel, Field


class Author(BaseModel):
    name: str
    email: str
    role: str = "writer"


class ArticleMeta(BaseModel):
    seo_title: str | None = None
    cover: str | None = None
    reading_time: int = 0


class Article(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str

    # 用 Pydantic 模型作为 JSON 字段类型，自动校验结构
    meta: ArticleMeta = Field(
        default_factory=ArticleMeta,
        sa_type=JSON,
    )
    authors: list[Author] = Field(
        default_factory=list,
        sa_type=JSON,
    )
```

---

## 常用小结

| 场景         | 关键参数                                               |
|------------|----------------------------------------------------|
| 自增主键       | `Field(default=None, primary_key=True)`            |
| 索引         | `Field(index=True)`                                |
| 唯一         | `Field(unique=True)`                               |
| 外键         | `Field(foreign_key="table.id")`                    |
| Python 默认值 | `default=` / `default_factory=`                    |
| 数据库默认值     | `sa_column_kwargs={"server_default": ...}`         |
| 自动更新       | `sa_column_kwargs={"onupdate": func.now()}`        |
| 自定义列类型     | `sa_type=...`                                      |
| 完整列控制      | `sa_column=Column(...)`                            |
| 关系         | `Relationship(back_populates=..., link_model=...)` |
