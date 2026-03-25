# SH-21 — 开发计划（download_logs HTTP）

**版本**: v1.0  

## 任务分解

1. **对齐验收**：`record_download` → `bool`；API **201** + JSON；未知技能 **404**。
2. **测试**：更新 RBAC 用例（201）；新增 TC-21-03/04/05。
3. **文档**：P3–P4 设计 + TRM/TVS/IAR/成果物清单。
4. **归档**：CHANGELOG、W5 DOC-ICR、`pipeline-state.json`、EP AC。

## 完成定义

- 全量 `uv run pytest`（skillhub）通过。
- EP AC 与 Test Cases 勾选完成。
