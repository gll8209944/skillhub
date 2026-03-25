# SH-21 — 模块详细设计（download_logs HTTP API）

**版本**: v1.0  

## 1. 范围

- API：`skillhub.api.v1.stats.record_download_log`
- 应用服务：`StatsService.record_download` → 返回 `bool`（是否写入）
- Schema：`RecordDownloadRequest`、`RecordDownloadResponse`

## 2. 行为

| 场景 | 处理 |
|------|------|
| 技能存在 | 插入 `DownloadLog`，`download_count += 1`，`commit`，失效 `stats:top:*` / `stats:trends:*` |
| 技能不存在 | service 返回 `False`；API 抛 **404** `Skill not found` |
| 未带 Token / 无效 | **401**（既有 JWT 依赖） |
| VIEWER 等低于 DEVELOPER | **403**（`require_role`） |

## 3. 非功能

- **非幂等**：每次成功调用新增一行日志。
- **内部受控**：不暴露在匿名公共路径；调用方需具备 DEVELOPER 角色（与当前 RBAC 矩阵一致）。

## 4. 与 CLI 路径关系

CLI `install` 等若直接调用 `StatsService.record_download`，行为不变；HTTP 入口为额外通道，不修改既有 CLI 写入规则。
