# SH-05 测试设计 — Skill CRUD + 版本管理 API

## DOC-TD (Test Design)

**任务包**: SH-05 | **版本**: V1.0 | **日期**: 2026-03-22

---

## 1. 测试策略

| 层级 | 工具 | 覆盖目标 | 数量 |
|------|------|---------|:----:|
| 单元测试 (UT) | pytest + unittest.mock | Service / Repository / Validator | ≥ 20 |
| 集成测试 (IT) | pytest + httpx.AsyncClient + testcontainers | API 端点 + DB 事务 | ≥ 12 |
| 目标覆盖率 | pytest-cov | 新增代码 ≥ 85% | — |

---

## 2. 单元测试用例

### 2.1 SkillService 单元测试

| TC ID | 用例 | DS | 输入 | 预期 |
|-------|------|:--:|------|------|
| UT-SVC-001 | 创建 Skill 成功 | API-006 | valid CreateSkillRequest | Skill 已持久化 + tags 关联 |
| UT-SVC-002 | 创建 Skill 名称重复 | API-006 | 已存在的 name | SkillAlreadyExistsError |
| UT-SVC-003 | 获取 Skill 详情 | API-006 | 存在的 name | SkillDetailResponse 含版本列表 |
| UT-SVC-004 | 获取不存在的 Skill | API-006 | 不存在的 name | SkillNotFoundError |
| UT-SVC-005 | 更新 Skill 描述 | API-006 | description 字段 | 仅 description 更新 |
| UT-SVC-006 | 更新 Skill tags | API-006 | tags 字段 | tags 全量替换 |
| UT-SVC-007 | 发布版本成功 | API-006 | valid tar.gz | Version + Dependencies 写入 + latest_version 更新 |
| UT-SVC-008 | 发布重复版本 | API-006 | 已存在的 version | VersionConflictError |
| UT-SVC-009 | 发布版本到不存在的 Skill | API-006 | invalid name | SkillNotFoundError |
| UT-SVC-010 | 发布版本 DB 失败回滚 | API-006 | DB write fail mock | session.rollback + MinIO 孤立容忍 |

### 2.2 SkillRepository 单元测试

| TC ID | 用例 | DS | 预期 |
|-------|------|:--:|------|
| UT-REPO-001 | create_skill 写入 | API-007 | Skill 行 + skill_tags 行 |
| UT-REPO-002 | get_by_name eager load | API-007 | tags + versions 一次加载 |
| UT-REPO-003 | version_exists true | API-007 | 已有版本返回 True |
| UT-REPO-004 | version_exists false | API-007 | 不存在返回 False |
| UT-REPO-005 | create_dependencies 批量 | API-007 | N 条 SkillDependency 行 |
| UT-REPO-006 | get_or_create_tags 幂等 | API-007 | 已有 tag 复用，新 tag 创建 |

### 2.3 UploadValidator 单元测试

| TC ID | 用例 | DS | 输入 | 预期 |
|-------|------|:--:|------|------|
| UT-VAL-001 | 合法 tar.gz + skill.json | PKG-004 | valid package | ValidatedPackage |
| UT-VAL-002 | 非 tar.gz 文件 | PKG-004 | random bytes | InvalidPackageError |
| UT-VAL-003 | tar.gz 但无 skill.json | PKG-004 | tar without skill.json | InvalidPackageError |
| UT-VAL-004 | skill.json schema 缺失 name | PKG-004 | {version: "1.0.0"} | ValidationError |
| UT-VAL-005 | 非法 semver 版本号 | PKG-004 | version: "abc" | InvalidPackageError |
| UT-VAL-006 | 合法 semver 带 pre-release | PKG-004 | version: "1.0.0-beta.1" | ValidatedPackage |
| UT-VAL-007 | SHA256 计算正确 | PKG-004 | known bytes | expected hash |

### 2.4 StorageAdapter 单元测试

| TC ID | 用例 | DS | 预期 |
|-------|------|:--:|------|
| UT-STOR-001 | upload_skill_package S3 key 格式 | INFRA-006 | skills/{name}/{ver}/{name}-{ver}.tar.gz |
| UT-STOR-002 | upload_skill_package 返回值 | INFRA-006 | (s3_key, sha256, file_size) |

---

## 3. 集成测试用例

| TC ID | 用例 | 端点 | 预期 |
|-------|------|------|------|
| IT-001 | 创建 Skill → 查询详情 | POST + GET | 201 → 200 含 versions=[] |
| IT-002 | 创建 Skill 名称重复 | POST × 2 | 201 → 409 |
| IT-003 | 发布首版 → 查询版本列表 | POST version + GET skill | latest_version 更新 |
| IT-004 | 发布第二版 → 最新版正确 | POST v2 + GET | latest_version = v2, versions[0] = v2 |
| IT-005 | 重复版本发布 | POST same version × 2 | 201 → 409 |
| IT-006 | 非法 tar.gz 上传 | POST random bytes | 400 INVALID_PACKAGE |
| IT-007 | tar.gz 缺失 skill.json | POST tar without skill.json | 400 INVALID_PACKAGE |
| IT-008 | 非法 semver | POST version: "bad" | 400 INVALID_SEMVER |
| IT-009 | 发布到不存在的 Skill | POST to unknown name | 404 SKILL_NOT_FOUND |
| IT-010 | PATCH 更新描述和 tags | PATCH + GET | 描述和 tags 已更新 |
| IT-011 | 查询不存在的版本 | GET versions/9.9.9 | 404 VERSION_NOT_FOUND |
| IT-012 | 发布带依赖的版本 → 依赖正确存储 | POST + GET version | dependencies 数组非空 |

---

## 4. 测试夹具

### 4.1 `conftest.py` 共享夹具

```python
@pytest_asyncio.fixture
async def db_session():
    # testcontainers PostgreSQL + apply Alembic migrations
    ...

@pytest.fixture
def valid_tarball() -> bytes:
    # 构造含 skill.json 的合法 tar.gz
    ...

@pytest.fixture
def invalid_tarball() -> bytes:
    # 不含 skill.json 的 tar.gz
    ...

@pytest_asyncio.fixture
async def client(db_session) -> AsyncIterator[httpx.AsyncClient]:
    # httpx.AsyncClient(transport=ASGITransport(app))
    ...
```

---

## 5. DS → TC 追溯矩阵

| DS ID | TC 覆盖 |
|-------|--------|
| DS-API-004 | IT-001, IT-002, IT-010, IT-011 |
| DS-API-005 | IT-003, IT-004, IT-005, IT-006, IT-007, IT-008, IT-009, IT-012 |
| DS-API-006 | UT-SVC-001 ~ UT-SVC-010 |
| DS-API-007 | UT-REPO-001 ~ UT-REPO-006 |
| DS-PKG-004 | UT-VAL-001 ~ UT-VAL-007 |
| DS-INFRA-006 | UT-STOR-001, UT-STOR-002 |
