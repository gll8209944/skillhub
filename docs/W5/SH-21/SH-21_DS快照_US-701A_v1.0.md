# SH-21 — DS 快照（US-701A）

| 字段 | 内容 |
|------|------|
| 任务包 | SH-21 |
| DR | US-701A（统一下载事件写入入口） |
| 来源 | PRD v1.1 / PRD-1.1-006 / RCT-W4-006 |
| 版本 | v1.0 |

## 变更影响摘要

- **正向**：为 `download_logs` 提供受控 HTTP 写入入口；与 `StatsService.record_download` 共用持久化与缓存失效逻辑。
- **反向**：需与 SH-19 趋势查询、SH-25 RBAC 矩阵对齐；未知 `skill_name` 时 API 返回 **404**（与此前 service 层静默跳过区分由 API 映射）。

## 子系统 DS 条目

| DS ID | 子系统 | 陈述 |
|-------|--------|------|
| DS-API-010 | SS-API | 提供 `POST /api/v1/download-logs`，JSON `{ skill_name, version }`；**DEVELOPER+**；成功 **201** + `{ skill_name, version }`；未认证 **401**；权限不足 **403**；校验失败 **422**；技能不存在 **404**；**非幂等**。 |
| DS-INFRA-008 | SS-INFRA | 写入 `download_logs` 与 `skills.download_count` 递增；与既有 ORM 模型一致。 |
| DS-AUTH-007 | SS-AUTH | 沿用 JWT + `require_role(DEVELOPER)`；无匿名写入口。 |

## 追溯

- DR **US-701A** → 本快照 DS-API-010 / DS-INFRA-008 / DS-AUTH-007
- 依赖 **SH-09**：`DownloadLog` 表与 `StatsService.record_download` 已存在

## Gate 3 自检

- [x] 每条 DR 至少 1 个 DS
- [x] DS 归属子系统唯一
