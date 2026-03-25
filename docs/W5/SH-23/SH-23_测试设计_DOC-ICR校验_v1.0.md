# SH-23 — 测试设计

**版本**: v1.0  

| ID | 场景 | 步骤 | 期望 |
|----|------|------|------|
| TC-23-01 | 模板 | 读取 `docs/templates/DOC-ICR_模板_v1.0.md` | 含五节说明 |
| TC-23-02 | 可填写性 | 存在 `SH-19_实现一致性检查报告_v1.0.md` | 五节齐全 |
| TC-23-03 | Gate FAIL | `check_doc_icr.py` 对残缺章节 | exit 1 |
| TC-23-04 | Gate PASS | `pytest skillhub/tests/unit/test_doc_icr_gate.py` + 脚本校验 W5 | exit 0 |
| TC-23-05 | 追溯 | W5 ICR 各节含 IAR / EP 路径 | 人工检查 |
