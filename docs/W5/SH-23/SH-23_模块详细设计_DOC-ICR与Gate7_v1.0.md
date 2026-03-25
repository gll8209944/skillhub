# SH-23 — 模块详细设计（DOC-ICR 与 Gate 7）

**版本**: v1.0  

## 组件

| 组件 | 职责 |
|------|------|
| `docs/templates/DOC-ICR_模板_v1.0.md` | 单包 / Sprint 汇总章节结构说明 |
| `tools/check_doc_icr.py` | 解析 `## {SN}` 或 `--standalone` 全文，校验五节标题 |
| `pipeline-orchestrator` Gate 7 | 强制 DOC-ICR；推荐运行校验脚本 |

## 规则

- 五节标题须单独成行：`##` 或 `###`，且含关键词「需求来源」「实现范围」「测试证据」「偏差说明」「结论」。
