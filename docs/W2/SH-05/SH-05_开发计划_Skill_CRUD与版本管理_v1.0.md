# SH-05 开发计划 — Skill CRUD + 版本管理 API

## DOC-DP (Development Plan)

**任务包**: SH-05 | **版本**: V1.0 | **日期**: 2026-03-22

---

## 1. 开发分期

| Phase | 内容 | DS 覆盖 | 依赖 |
|:-----:|------|---------|------|
| 1 | 基础设施层：Session 管理 + 存储适配器 + 错误体系 | INFRA-006 | W1 (config, models) |
| 2 | 领域层：DTO + Repository + 上传校验 | API-004(DTO), API-007, PKG-004 | Phase 1 |
| 3 | 应用层：SkillService + 事务编排 | API-006 | Phase 2 |
| 4 | 适配层：API 路由 + main.py 注册 + 异常处理器 | API-004(路由), API-005 | Phase 3 |
| 5 | 测试：UT ≥ 20 + IT ≥ 12 | 全部 | Phase 4 |

---

## 2. 详细任务清单

### Phase 1 — 基础设施层

| # | 任务 | 文件 | AC 对应 |
|---|------|------|---------|
| 1.1 | 创建 `api/deps.py`：AsyncSession 工厂 + get_session 依赖 | api/deps.py | — |
| 1.2 | 创建 `core/storage.py`：StorageAdapter（upload + presigned URL） | core/storage.py | — |
| 1.3 | 创建 `core/exceptions.py`：业务异常类 4 种 | core/exceptions.py | — |
| 1.4 | 注册全局异常处理器到 main.py | main.py | — |

### Phase 2 — 领域层

| # | 任务 | 文件 | AC 对应 |
|---|------|------|---------|
| 2.1 | 创建 `schemas/skill.py`：3 个请求 + 2 个响应 DTO | schemas/skill.py | AC-8 |
| 2.2 | 创建 `schemas/version.py`：2 个响应 DTO | schemas/version.py | AC-8 |
| 2.3 | 创建 `repositories/skill_repo.py`：7 个方法 | repositories/skill_repo.py | AC-9 |
| 2.4 | 创建 `pkg/application/upload_validator.py`：校验管道 | pkg/application/upload_validator.py | AC-6 |

### Phase 3 — 应用层

| # | 任务 | 文件 | AC 对应 |
|---|------|------|---------|
| 3.1 | 创建 `services/skill_service.py`：5 个核心方法 | services/skill_service.py | AC-1~5, AC-7, AC-9 |

### Phase 4 — 适配层

| # | 任务 | 文件 | AC 对应 |
|---|------|------|---------|
| 4.1 | 创建 `api/v1/skills.py`：POST + GET + PATCH 3 个端点 | api/v1/skills.py | AC-1, AC-3, AC-5 |
| 4.2 | 创建 `api/v1/versions.py`：POST + GET 2 个端点 | api/v1/versions.py | AC-2, AC-4 |
| 4.3 | 更新 `main.py`：注册 skills_router + versions_router | main.py | — |

### Phase 5 — 测试

| # | 任务 | 文件 | 数量 |
|---|------|------|:----:|
| 5.1 | UT: UploadValidator (UT-VAL-001~007) | tests/unit/test_upload_validator.py | 7 |
| 5.2 | UT: SkillService (UT-SVC-001~010) | tests/unit/test_skill_service.py | 10 |
| 5.3 | UT: SkillRepository (UT-REPO-001~006) | tests/unit/test_skill_repo.py | 6 |
| 5.4 | UT: StorageAdapter (UT-STOR-001~002) | tests/unit/test_storage.py | 2 |
| 5.5 | IT: API 集成测试 (IT-001~012) | tests/integration/test_skill_api.py | 12 |

---

## 3. AC 映射

| AC # | 描述 | Phase | TC 覆盖 |
|:----:|------|:-----:|---------|
| AC-1 | POST /api/v1/skills — 创建 | 4 | IT-001, IT-002 |
| AC-2 | POST /api/v1/skills/{name}/versions — 上传 + 校验 | 4 | IT-003~009, IT-012 |
| AC-3 | GET /api/v1/skills/{name} — 详情 + 版本列表 | 4 | IT-001, IT-003, IT-004 |
| AC-4 | GET /api/v1/skills/{name}/versions/{version} — 版本详情 | 4 | IT-011 |
| AC-5 | PATCH /api/v1/skills/{name} — 更新 | 4 | IT-010 |
| AC-6 | skill.json schema 校验 | 2 | UT-VAL-001~007, IT-006~008 |
| AC-7 | 重复 name+version → 409 | 3 | UT-SVC-008, IT-005 |
| AC-8 | Pydantic DTO 完整定义 | 2 | 编译通过 + UT 间接验证 |
| AC-9 | 事务边界：skill + version + deps 同一事务 | 3 | UT-SVC-007, UT-SVC-010, IT-003, IT-012 |

---

## 4. 风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| MinIO 不可用导致上传失败 | 版本发布功能不可用 | StorageAdapter 封装异常 → 500 + 结构化日志 |
| 大文件上传内存压力 | OOM | 限制上传大小 (config: max_upload_size=50MB) |
| 事务 + MinIO 非原子 | 孤立 MinIO 对象 | 容忍策略 + 定期 GC（参考 SA V1.1） |
| SH-07 未合并时权限暴露 | PATCH/POST 任何人可调用 | 占位鉴权装饰器，SH-07 替换为 Depends(require_role) |
