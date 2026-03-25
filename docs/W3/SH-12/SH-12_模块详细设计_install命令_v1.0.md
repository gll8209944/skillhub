# SH-12 模块详细设计 — install 命令

**任务包**: SH-12 | **Sprint**: W3 | **版本**: v1.0

---

## 1. 域层

### DS-CLI-013: InstallPlan + InstalledRecord

```python
@dataclass(frozen=True)
class ResolvedPackage:
    name: str
    version: str
    sha256: str

@dataclass(frozen=True)
class InstallPlan:
    target: ResolvedPackage
    dependencies: list[ResolvedPackage]  # 拓扑排序

    @property
    def all_packages(self) -> list[ResolvedPackage]:
        return self.dependencies + [self.target]

@dataclass
class InstalledRecord:
    name: str
    version: str
    agent_type: str
    installed_at: str  # ISO 8601
    dependencies: list[str]
```

---

## 2. 应用层

### DS-CLI-013: InstallUseCase

```python
class InstallUseCase:
    def __init__(self, resolver, fetcher, layout, registry): ...

    def execute(self, name, version, agent, skip_deps, project_dir) -> list[str]:
        # 1. 解析依赖
        plan = self._resolver.resolve(name, version) if not skip_deps
              else InstallPlan(target=ResolvedPackage(name, version, ""), dependencies=[])
        # 2. 检查已安装 → 提示覆盖
        # 3. 按拓扑顺序下载 + SHA256 校验 + 解包到 agent 目录
        # 4. 写入 .installed.json
        return [p.name for p in plan.all_packages]
```

---

## 3. 基础设施层

### DS-CLI-014: AgentLayoutAdapter

```python
class AgentLayoutAdapter:
    @staticmethod
    def detect(project_dir: Path) -> str:
        if (project_dir / ".cursor").is_dir(): return "cursor"
        if (project_dir / ".claude").is_dir(): return "claude-code"
        return "cursor"  # 默认

    def install_path(self, project_dir, name, agent) -> Path:
        if agent == "cursor":
            return project_dir / ".cursor" / "skills" / name
        return project_dir / ".claude" / "plugins" / name

    def extract(self, tarball_bytes, target_dir): ...
```

### DS-CLI-015: ArtifactFetcher

```python
class ArtifactFetcher:
    def __init__(self, http_client): ...

    def download(self, name, version) -> tuple[bytes, str]:
        resp = self._http.get(f"/api/v1/skills/{name}/versions/{version}/download")
        resp.raise_for_status()
        data = resp.content
        expected_sha = resp.headers.get("x-sha256", "")
        return data, expected_sha

    @staticmethod
    def verify(data: bytes, expected_sha: str) -> bool:
        return hashlib.sha256(data).hexdigest() == expected_sha
```

### DS-CLI-016: ResolveClient

```python
class ResolveClient:
    def __init__(self, http_client): ...

    def resolve(self, name, version=None) -> InstallPlan:
        body = {"root": {name: version or "*"}}
        resp = self._http.post("/api/v1/resolve", json=body)
        resp.raise_for_status()
        data = resp.json()
        # 解析 resolved 列表 → InstallPlan
```

### DS-CLI-017: InstallRegistry

```python
REGISTRY_FILE = ".installed.json"

class InstallRegistry:
    def load(self, project_dir) -> dict[str, InstalledRecord]: ...
    def save(self, project_dir, records: dict[str, InstalledRecord]): ...
    def add(self, project_dir, record: InstalledRecord): ...
    def remove(self, project_dir, name: str): ...
    def is_installed(self, project_dir, name: str) -> bool: ...
```

---

## 4. 命令层

### DS-CLI-013: install 命令

```python
@cli.command()
@click.argument("spec")  # name or name@version
@click.option("--agent", type=click.Choice(["cursor", "claude-code"]))
@click.option("--skip-deps", is_flag=True)
@click.pass_context
def install(ctx, spec, agent, skip_deps):
    name, version = parse_spec(spec)
    if not agent:
        agent = AgentLayoutAdapter.detect(Path.cwd())
    use_case = InstallUseCase(...)
    installed = use_case.execute(name, version, agent, skip_deps, Path.cwd())
    print_success(f"Installed {len(installed)} package(s)")
```

---

## 5. 错误处理

| 异常 | 触发 | 提示 |
|------|------|------|
| `PackageNotFoundError` | 404 | "Package '{name}' not found." |
| `IntegrityError` | SHA256 不匹配 | "SHA256 mismatch for {name}@{ver}. Download corrupted." |
| `DependencyResolutionError` | /resolve 422 | "Cannot resolve dependencies: {detail}" |
