# SH-05 模块详细设计 — Skill CRUD + 版本管理 API

## DOC-DD (Detailed Design)

**任务包**: SH-05 | **版本**: V1.0 | **日期**: 2026-03-22

---

## 1. 模块总览

SH-05 在 W1 基础设施之上新增 6 个模块，按 Clean Architecture 分层：

```
skillhub/src/skillhub/
├── api/v1/
│   ├── skills.py         ← DS-API-004: Skill CRUD 路由
│   └── versions.py       ← DS-API-005: 版本发布路由
├── schemas/
│   ├── skill.py          ← DS-API-004: Pydantic DTO
│   └── version.py        ← DS-API-005: Pydantic DTO
├── services/
│   └── skill_service.py  ← DS-API-006: 应用服务
├── repositories/
│   └── skill_repo.py     ← DS-API-007: 数据仓储
├── pkg/application/
│   └── upload_validator.py ← DS-PKG-004: 上传校验管道
└── core/
    └── storage.py        ← DS-INFRA-006: MinIO 存储适配器
```

**依赖关系**（调用方向 →）：

```
api/v1/skills.py ──→ services/skill_service.py ──→ repositories/skill_repo.py
api/v1/versions.py ─┘                          ├──→ pkg/application/upload_validator.py
                                                └──→ core/storage.py
```

---

## 2. Pydantic DTO 设计（DS-API-004 / DS-API-005）

### 2.1 `schemas/skill.py`

```python
class CreateSkillRequest(BaseModel):
    name: str                        # ^[a-z0-9_-]+(/[a-z0-9_-]+)?$ max 128
    namespace: str = "default"       # max 128
    display_name: str = ""           # 为空时 Service 层自动从 name 派生
    description: str = ""            # max 2000
    tags: list[str] = []             # 每项 max 64

class UpdateSkillRequest(BaseModel):
    description: str | None = None
    tags: list[str] | None = None

class SkillSummaryResponse(BaseModel):
    name: str
    namespace: str
    display_name: str
    description: str
    category: str
    latest_version: str | None
    download_count: int
    tags: list[str]
    created_at: datetime
    updated_at: datetime

class SkillDetailResponse(SkillSummaryResponse):
    versions: list[VersionSummary]    # 版本列表（按发布时间降序）

class VersionSummary(BaseModel):
    version: str
    changelog: str
    checksum_sha256: str
    file_size: int
    published_at: datetime | None
```

### 2.2 `schemas/version.py`

```python
class PublishVersionResponse(BaseModel):
    skill_name: str
    version: str
    checksum_sha256: str
    s3_key: str
    file_size: int
    dependencies_count: int
    published_at: datetime

class VersionDetailResponse(BaseModel):
    version: str
    changelog: str
    checksum_sha256: str
    s3_key: str
    file_size: int
    skill_meta: dict | None
    published_at: datetime | None
    dependencies: list[DependencyInfo]

class DependencyInfo(BaseModel):
    name: str
    version_constraint: str
    optional: bool
```

---

## 3. API 路由设计（DS-API-004 / DS-API-005）

### 3.1 `api/v1/skills.py`

| 方法 | 路径 | 功能 | 认证 |
|------|------|------|------|
| POST | `/api/v1/skills` | 创建 Skill | 占位（SH-07 收紧） |
| GET | `/api/v1/skills/{name}` | Skill 详情 + 版本列表 | 无 |
| PATCH | `/api/v1/skills/{name}` | 更新描述/tags | 占位（SH-07 收紧） |

**依赖注入**：通过 FastAPI `Depends` 注入 `SkillService`，`SkillService` 通过构造函数接收 `AsyncSession`。

```python
async def get_skill_service(session: AsyncSession = Depends(get_session)) -> SkillService:
    return SkillService(session=session, storage=get_storage())

@router.post("/skills", status_code=201, response_model=SkillSummaryResponse)
async def create_skill(req: CreateSkillRequest, svc: SkillService = Depends(get_skill_service)):
    ...

@router.get("/skills/{name}", response_model=SkillDetailResponse)
async def get_skill(name: str, svc: SkillService = Depends(get_skill_service)):
    ...

@router.patch("/skills/{name}", response_model=SkillSummaryResponse)
async def update_skill(name: str, req: UpdateSkillRequest, svc: SkillService = Depends(get_skill_service)):
    ...
```

### 3.2 `api/v1/versions.py`

| 方法 | 路径 | 功能 | 认证 |
|------|------|------|------|
| POST | `/api/v1/skills/{name}/versions` | 发布版本（上传 tar.gz） | 占位 |
| GET | `/api/v1/skills/{name}/versions/{version}` | 版本详情 | 无 |

```python
@router.post("/skills/{name}/versions", status_code=201, response_model=PublishVersionResponse)
async def publish_version(
    name: str,
    file: UploadFile,
    changelog: str = Form(""),
    svc: SkillService = Depends(get_skill_service),
):
    ...

@router.get("/skills/{name}/versions/{version}", response_model=VersionDetailResponse)
async def get_version(name: str, version: str, svc: SkillService = Depends(get_skill_service)):
    ...
```

---

## 4. 应用服务设计（DS-API-006）

### 4.1 `services/skill_service.py` — SkillService

**职责**: 业务逻辑编排，事务边界控制。

```python
class SkillService:
    def __init__(self, session: AsyncSession, storage: StorageAdapter):
        self._session = session
        self._repo = SkillRepository(session)
        self._storage = storage
        self._validator = UploadValidator()
```

**核心方法**:

| 方法 | 输入 | 输出 | 事务 |
|------|------|------|------|
| `create_skill(req)` | CreateSkillRequest | SkillSummaryResponse | 单事务 |
| `get_skill(name)` | str | SkillDetailResponse | 只读 |
| `update_skill(name, req)` | UpdateSkillRequest | SkillSummaryResponse | 单事务 |
| `publish_version(name, file, changelog)` | bytes + str | PublishVersionResponse | 单事务 + MinIO |
| `get_version(name, version)` | str, str | VersionDetailResponse | 只读 |

### 4.2 `publish_version` 编排流程

```
1. validate_upload(file_bytes)          → ValidatedPackage
2. repo.get_by_name(name)              → Skill (404 if not found)
3. repo.version_exists(skill_id, ver)  → bool (409 if true)
4. storage.upload(name, ver, bytes)    → (s3_key, sha256, size)
5. repo.create_version(...)            → SkillVersion
6. repo.create_dependencies(...)       → [SkillDependency]
7. repo.update_latest_version(skill, ver)
8. session.commit()
```

**失败补偿**: 若步骤 5-7 数据库写入失败，步骤 4 上传的 MinIO 对象成为孤立文件。采用**容忍策略**（定期 GC 清理无元数据引用的 MinIO 对象），不引入分布式事务。参考 ADR 于系统架构设计 V1.1。

### 4.3 `create_skill` 逻辑

```
1. 校验 name 格式（DTO 层 Pydantic regex 已保证）
2. repo.get_by_name(name) → 不存在才继续 (409 if exists)
3. 派生 display_name: if not req.display_name → name.replace("-", " ").title()
4. 处理 tags: 查找/创建 Tag 记录
5. repo.create_skill(Skill(name, namespace, display_name, ...))
6. session.commit()
```

---

## 5. 数据仓储设计（DS-API-007）

### 5.1 `repositories/skill_repo.py` — SkillRepository

```python
class SkillRepository:
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create_skill(self, skill: Skill) -> Skill
    async def get_by_name(self, name: str) -> Skill | None          # selectinload(tags, versions)
    async def update_skill(self, skill: Skill, **kwargs) -> Skill
    async def create_version(self, version: SkillVersion) -> SkillVersion
    async def version_exists(self, skill_id: UUID, version: str) -> bool
    async def get_version(self, skill_id: UUID, version: str) -> SkillVersion | None
    async def create_dependencies(self, deps: list[SkillDependency]) -> None
    async def get_or_create_tags(self, tag_names: list[str]) -> list[Tag]
```

**查询优化**:
- `get_by_name` 使用 `selectinload(Skill.versions)` + `selectinload(Skill.tags)` 避免 N+1
- `version_exists` 使用 `select(exists(...))` 轻量查询
- 版本列表按 `published_at DESC` 排序

---

## 6. 上传校验管道设计（DS-PKG-004）

### 6.1 `pkg/application/upload_validator.py`

```python
@dataclass
class ValidatedPackage:
    manifest: SkillManifest
    raw_bytes: bytes
    sha256: str

class UploadValidator:
    def validate(self, file_bytes: bytes) -> ValidatedPackage:
        self._check_tarball(file_bytes)        # 非法 tar.gz → 400
        manifest_json = self._extract_skill_json(file_bytes)  # 缺失 → 400
        manifest = self._parse_manifest(manifest_json)         # 校验失败 → 422
        self._check_semver(manifest.version)                   # 非法版本 → 400
        sha256 = compute_sha256(file_bytes)
        return ValidatedPackage(manifest=manifest, raw_bytes=file_bytes, sha256=sha256)
```

**校验项**:

| 步骤 | 校验内容 | 失败 HTTP 码 | 错误消息 |
|------|---------|-------------|---------|
| 1 | tar.gz 格式合法 | 400 | "Invalid tar.gz archive" |
| 2 | skill.json 存在 | 400 | "skill.json not found in archive" |
| 3 | SkillManifest schema | 422 | Pydantic 校验详情 |
| 4 | semver 格式 | 400 | "Invalid semver: {version}" |

---

## 7. MinIO 存储适配器设计（DS-INFRA-006）

### 7.1 `core/storage.py`

```python
class StorageAdapter:
    def __init__(self, client: Minio, bucket: str):
        self._client = client
        self._bucket = bucket

    def upload_skill_package(self, name: str, version: str, data: bytes) -> tuple[str, str, int]:
        """返回 (s3_key, sha256, file_size)"""
        s3_key = f"skills/{name}/{version}/{name}-{version}.tar.gz"
        sha256 = compute_sha256(data)
        self._client.put_object(self._bucket, s3_key, io.BytesIO(data), len(data),
                                content_type="application/gzip")
        return s3_key, sha256, len(data)

    def get_download_url(self, s3_key: str, expires: timedelta = timedelta(hours=1)) -> str:
        return self._client.presigned_get_object(self._bucket, s3_key, expires=expires)
```

**S3 Key 约定**: `skills/{name}/{version}/{name}-{version}.tar.gz`

---

## 8. FastAPI 依赖注入与 Session 管理

### 8.1 `api/deps.py`

```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

engine = create_async_engine(settings.database_url, pool_size=5, max_overflow=10)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session

_storage: StorageAdapter | None = None

def get_storage() -> StorageAdapter:
    global _storage
    if _storage is None:
        client = Minio(settings.minio_endpoint, settings.minio_access_key,
                       settings.minio_secret_key, secure=settings.minio_secure)
        _storage = StorageAdapter(client, settings.minio_bucket)
    return _storage
```

### 8.2 `main.py` 路由注册

```python
from skillhub.api.v1.skills import router as skills_router
from skillhub.api.v1.versions import router as versions_router

app.include_router(skills_router, prefix="/api/v1")
app.include_router(versions_router, prefix="/api/v1")
```

---

## 9. 错误处理

### 9.1 业务异常定义

```python
class SkillNotFoundError(Exception): ...     # → 404
class SkillAlreadyExistsError(Exception): ... # → 409
class VersionConflictError(Exception): ...    # → 409
class InvalidPackageError(Exception): ...     # → 400
```

### 9.2 全局异常处理器

在 `main.py` 中注册 `@app.exception_handler`，将业务异常映射为统一 JSON 错误响应：

```json
{
  "error": {
    "code": "SKILL_NOT_FOUND",
    "message": "Skill 'my-skill' not found",
    "detail": null
  }
}
```
