# SH-19 — DS 快照（US-702A）

| 字段 | 内容 |
|------|------|
| 任务包 | SH-19 |
| DR | US-702A（查看下载趋势时间序列） |
| 来源 | PRD v1.1 / RCT-W4-001 |
| 版本 | v1.0 |

## 变更影响摘要

- **正向**：在既有 `download_logs` 与 `StatsService` 上新增按日聚合能力；统计页由 mock 趋势改为真实 API。
- **反向**：不影响 `record_download` 语义；需扩展 stats 缓存失效模式。

## 子系统 DS 条目

| DS ID | 子系统 | 陈述 |
|-------|--------|------|
| DS-API-008 | SS-API | 提供 `GET /api/v1/stats/trends`，查询参数 `days`（1~365，默认 30），响应 `{ trends: [{ date, downloads }] }`；须认证（401 无 token）。 |
| DS-WEB-002 | SS-WEB | `StatsPanel` 通过 TanStack Query 拉取趋势；无数据展示空态文案，不使用合成趋势数组。 |
| DS-INFRA-007 | SS-INFRA | 按 UTC 日历日聚合 `downloaded_at`；补充 `download_logs(downloaded_at)` 索引以优化区间扫描。 |

## 追溯

- DR **US-702A** → 本快照 DS-API-008 / DS-WEB-002 / DS-INFRA-007
- 依赖 **SH-09**：`DownloadLog` 表与 `StatsService.record_download` 已存在

## Gate 3 自检

- [x] 每条 DR 至少 1 个 DS
- [x] DS 归属子系统唯一
