# SH-25 — 模块详细设计：RBAC 越权 E2E

## 测试架构

- **引擎**：SQLite + `aiosqlite`，`Base.metadata.create_all` 与 `test_skill_api` 同构。
- **HTTP**：`httpx.AsyncClient` + `ASGITransport(app)`。
- **身份**：`app.dependency_overrides[get_current_user]` / `get_current_user_optional` 绑定 `Principal`；匿名用例不覆盖，依赖无 Bearer → 401。
- **播种**：`rbac_seed_skill` fixture 以 DEVELOPER 调用 `POST /api/v1/skills` 后 **显式 pop** 覆盖，避免与后续角色夹具顺序冲突。

## API 变更（支撑写入侧验证）

- **路由**：`stats.py` 增加 `POST /api/v1/download-logs`
- **体**：`RecordDownloadRequest`（`skill_name`, `version`）
- **权限**：`require_role(Role.DEVELOPER)`（ADMIN 含 DEVELOPER）
- **行为**：委托 `StatsService.record_download`；成功 **201** + `{ skill_name, version }`（与 SH-21 一致）；未知技能 **404**

## 无副作用断言

- `skills` 表：`func.count()` 在匿名/VIEWER 拒绝创建前后一致。
- `download_logs`：VIEWER/匿名调用 `download-logs` 前后行数一致。
- `Skill.display_name`：VIEWER PATCH 拒绝后不变。

## CI

- Workflow：`.github/workflows/skillhub-rbac-e2e.yml`
- 触发：`schedule` 02:00 UTC、`workflow_dispatch`、`push` tags `skillhub-v*`
- 命令：`pytest tests/integration/test_rbac_e2e.py -vv --log-cli-level=INFO` 后全量 `pytest -q`
