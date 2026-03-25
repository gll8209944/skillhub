# SH-11 联调运行手册 — publish + init

**任务包**: SH-11 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 环境准备

```bash
cd skillhub/cli
uv sync --all-extras
```

## 2. 单元测试

```bash
uv run --python 3.11 pytest tests/ -v --cov=skillhub_cli --cov-report=term-missing
```

预期: 62 passed, 95% coverage

## 3. CLI 烟测

### 3.1 help 验证

```bash
PYTHONPATH=src .venv/bin/python3 -c "
from click.testing import CliRunner
from skillhub_cli.main import cli
r = CliRunner().invoke(cli, ['--help'])
print(r.output)
"
```

预期: 6 个命令 (health, init, login, logout, publish, whoami)

### 3.2 init 命令

```bash
PYTHONPATH=src .venv/bin/python3 -c "
from click.testing import CliRunner
from skillhub_cli.main import cli
runner = CliRunner()
with runner.isolated_filesystem():
    r = runner.invoke(cli, ['init', 'my-test-skill'])
    print('Exit:', r.exit_code)
    print(r.output)
    import os; print('Files:', os.listdir('my-test-skill'))
"
```

预期: exit 0, 创建 skill.json + SKILL.md + README.md

### 3.3 publish --dry-run

```bash
PYTHONPATH=src .venv/bin/python3 -c "
import json, os
from click.testing import CliRunner
from skillhub_cli.main import cli
runner = CliRunner()
with runner.isolated_filesystem():
    json.dump({'name':'test','version':'1.0.0','description':'d','author':'a'}, open('skill.json','w'))
    open('SKILL.md','w').write('# test')
    r = runner.invoke(cli, ['publish', '--dry-run'])
    print('Exit:', r.exit_code)
    print(r.output)
"
```

预期: exit 0, "Dry run complete"

## 4. 集成测试（需 Keycloak + 后端 API）

```bash
# 需要后端服务运行在 http://localhost:8000
# 需要 Keycloak Device Grant 已配置
skillhub login
skillhub init my-new-skill
cd my-new-skill
# 编辑 skill.json 填充 description + author
skillhub publish
```

## 5. 实际执行记录

```
# 2026-03-22 执行结果
62 passed in 0.43s
Coverage: 95% (560 stmts, 27 missed)
CLI smoke: init ✅ / publish --dry-run ✅ / help ✅
联调级别: L2（进程内模拟，无真实后端 API）
```
