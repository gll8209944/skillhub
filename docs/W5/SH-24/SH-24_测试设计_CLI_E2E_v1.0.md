# SH-24 — 测试设计：CLI E2E

**版本**: v1.0  

## 用例映射（EP）

| ID | 描述 | 实现 |
|----|------|------|
| TC-24-01 | `make e2e` 本地可跑 | `Makefile` + `run.sh` |
| TC-24-02 | CI 启 Compose | `cli-e2e.yml` step |
| TC-24-03 | 健康检查后跑 CLI | `run.sh` 中 `api_healthy` 门禁 |
| TC-24-04 | login 场景 | ROPC mock token + `whoami` |
| TC-24-05 | `search` | `test_e2e_02_search` |
| TC-24-06 | `info` | `test_e2e_03_info_install_roundtrip` |
| TC-24-07 | `install` | 同上 + 目录断言 |
| TC-24-08 | 失败可排障 | workflow artifact 上传 API 日志 |

## pytest

- 路径: `tests/e2e/test_cli_real_stack.py`
- 标记: `@pytest.mark.e2e`
- 跳过: `SKILLHUB_CLI_E2E != 1`（默认全量 `pytest` 不依赖 Docker）

## 断言要点

- `whoami` exit 0，stdout 含用户名/角色表。
- `search` exit 0（无结果亦成功）。
- `info` / `install`：HTTP 201 发布版本后 CLI 成功；`.cursor/skills/{name}` 存在且含 `skill.json` 或 `README.md`。
