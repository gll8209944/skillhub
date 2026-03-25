# SH-25 — DS 快照（NFR-SEC-001）

| 字段 | 内容 |
|------|------|
| 任务包 | SH-25 |
| DR | NFR-SEC-001（RBAC 越权端到端验证） |
| 来源 | PRD v1.1 / PRD-1.1-007 / RCT-W4-007 |
| 版本 | v1.0 |

## 变更影响摘要

- **正向**：新增 `POST /api/v1/download-logs`（与 SH-21 路径对齐）供写入侧 E2E 验证；补充 `tests/integration/test_rbac_e2e.py` 与 Nightly workflow。
- **反向**：不改变既有 `require_role(DEVELOPER)` 语义；`GET /stats/trends` 仍为「仅需登录」。

## 子系统 DS 条目

| DS ID | 子系统 | 陈述 |
|-------|--------|------|
| DS-QA-003 | SS-QA | 维护 ≥8 条 RBAC 越权场景用 pytest+httpx 执行；侧写数据库行数/字段不变；CI workflow 保留 `-vv` 与 `--log-cli-level=INFO` 审计输出。 |
| DS-AUTH-005 | SS-AUTH | 使用 Principal 夹具模拟 VIEWER / DEVELOPER / TEAM_LEAD / ADMIN；匿名请求不注入 override，走 `get_current_user_optional` 空 token 路径。 |
| DS-API-011 | SS-API | `POST /api/v1/download-logs`：`RecordDownloadRequest`；`require_role(Role.DEVELOPER)`；成功 **201** + `RecordDownloadResponse`；拒绝/未知技能路径不得增加 `download_logs` 行。 |

## 执行计划矩阵对齐说明

- 当前代码库无 `DELETE /api/v1/skills/{name}`；矩阵中「删除」类场景映射为 **VIEWER 禁止发布版本（POST versions → 403）**。
- 「DEVELOPER 删除他人 Skill」在无资源级 ACL 时无法得到 403；以 **TEAM_LEAD 禁止创建 Skill（403）** 覆盖「非 DEVELOPER 写能力」缺口。

## Gate 3 自检

- [x] 每条 DR 至少 1 个 DS
- [x] DS 归属子系统唯一
