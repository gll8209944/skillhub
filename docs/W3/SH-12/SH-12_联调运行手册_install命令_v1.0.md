# SH-12 联调运行手册 — install 命令

**任务包**: SH-12 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 环境要求

```bash
cd skillhub/cli
uv sync --python 3.11
```

## 2. 单元测试

```bash
cd skillhub/cli
uv run --python 3.11 pytest tests/ -v --cov=skillhub_cli --cov-report=term-missing --tb=short
```

预期: 88 passed, 95% coverage

## 3. CLI Smoke 测试

### 3.1 帮助文本

```bash
uv run --python 3.11 skillhub install --help
```

预期: 显示 SPEC, --agent, --skip-deps, -y 参数

### 3.2 无参数

```bash
uv run --python 3.11 skillhub install
```

预期: exit 2, 缺少 SPEC 参数

### 3.3 skip-deps 安装（需要后端服务）

```bash
uv run --python 3.11 skillhub install my-skill --skip-deps
```

预期: 如后端可用则安装成功；不可用则连接错误

## 4. 联调说明

- 联调级别: L2（进程内模拟）
- CLI install 命令依赖后端 /resolve 和 /download API（SH-09）
- 当前后端未部署，通过 mock 测试覆盖
