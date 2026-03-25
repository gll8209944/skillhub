# SH-11 模块详细设计 — publish + init

**任务包**: SH-11 | **Sprint**: W3 | **版本**: v1.0
**DS 覆盖**: DS-CLI-008 ~ DS-CLI-012

---

## 1. 域层

### 1.1 DS-CLI-010: SkillManifest + ValidationResult

```python
@dataclass(frozen=True)
class SkillManifest:
    name: str
    version: str
    description: str
    author: str
    agent_types: list[str] = field(default_factory=lambda: ["cursor"])
    dependencies: dict[str, str] = field(default_factory=dict)
    keywords: list[str] = field(default_factory=list)

@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    errors: list[str]
    warnings: list[str]

SLUG_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")

def validate_manifest(m: SkillManifest) -> ValidationResult:
    errors, warnings = [], []
    if not SLUG_RE.match(m.name):
        errors.append(f"name '{m.name}' must be lowercase slug")
    if not _is_semver(m.version):
        errors.append(f"version '{m.version}' must be valid semver")
    if not m.description:
        errors.append("description is required")
    if not m.author:
        errors.append("author is required")
    for dep_name, constraint in m.dependencies.items():
        if not SLUG_RE.match(dep_name):
            errors.append(f"dependency '{dep_name}' must be slug")
    return ValidationResult(valid=len(errors) == 0, errors=errors, warnings=warnings)
```

### 1.2 DS-CLI-011: PackageBundle

```python
@dataclass(frozen=True)
class PackageBundle:
    data: bytes
    sha256: str
    size: int
    file_count: int
```

---

## 2. 应用层

### 2.1 DS-CLI-012: PublishPort 协议

```python
class PublishPort(Protocol):
    def create_skill(self, manifest: SkillManifest) -> dict: ...
    def upload_version(self, name: str, version: str, tarball: bytes, sha256: str) -> dict: ...
```

### 2.2 DS-CLI-008: InitUseCase

```python
class InitUseCase:
    TEMPLATES = {"basic", "with-deps", "orchestrator"}

    def execute(self, name: str, template: str, target_dir: Path) -> Path:
        manifest = self._build_manifest(name, template)
        self._write_skill_json(target_dir, manifest)
        self._write_skill_md(target_dir, name)
        self._write_readme(target_dir, name)
        return target_dir
```

### 2.3 DS-CLI-009: PublishUseCase

```python
class PublishUseCase:
    def __init__(self, packager: Packager, publisher: PublishPort):
        ...

    def validate(self, project_dir: Path) -> tuple[SkillManifest, ValidationResult]:
        manifest = self._load_manifest(project_dir)
        result = validate_manifest(manifest)
        return manifest, result

    def package(self, project_dir: Path, manifest: SkillManifest) -> PackageBundle:
        return self._packager.build(project_dir)

    def publish(self, manifest: SkillManifest, bundle: PackageBundle) -> dict:
        return self._publisher.upload_version(
            manifest.name, manifest.version, bundle.data, bundle.sha256
        )
```

---

## 3. 基础设施层

### 3.1 DS-CLI-011: Packager

```python
EXCLUDE_PATTERNS = {".git", "__pycache__", "node_modules", ".venv", "*.pyc", ".DS_Store"}

class Packager:
    def build(self, project_dir: Path) -> PackageBundle:
        buf = io.BytesIO()
        count = 0
        with tarfile.open(fileobj=buf, mode="w:gz") as tar:
            for path in project_dir.rglob("*"):
                if self._should_exclude(path, project_dir):
                    continue
                tar.add(path, arcname=path.relative_to(project_dir))
                count += 1
        data = buf.getvalue()
        sha = hashlib.sha256(data).hexdigest()
        return PackageBundle(data=data, sha256=sha, size=len(data), file_count=count)
```

### 3.2 DS-CLI-012: PublishClient

```python
class PublishClient:
    def __init__(self, http_client: httpx.Client):
        self._http = http_client

    def create_skill(self, manifest: SkillManifest) -> dict:
        resp = self._http.post("/api/v1/skills", json={...})
        if resp.status_code == 409:
            return {"exists": True}
        resp.raise_for_status()
        return resp.json()

    def upload_version(self, name: str, version: str, tarball: bytes, sha256: str) -> dict:
        resp = self._http.post(
            f"/api/v1/skills/{name}/versions",
            files={"file": (f"{name}-{version}.tar.gz", tarball, "application/gzip")},
            data={"version": version, "sha256_digest": sha256},
        )
        if resp.status_code == 409:
            raise VersionConflictError(name, version)
        resp.raise_for_status()
        return resp.json()
```

---

## 4. 适配器层（Commands）

### 4.1 DS-CLI-008: init 命令

```python
@cli.command()
@click.argument("name")
@click.option("--template", "-t", type=click.Choice(["basic", "with-deps", "orchestrator"]), default="basic")
def init(name: str, template: str):
    target = Path.cwd() / name
    InitUseCase().execute(name, template, target)
    print_success(f"Skill project '{name}' created at {target}")
```

### 4.2 DS-CLI-009: publish 命令

```python
@cli.command()
@click.option("--dry-run", is_flag=True)
@click.pass_context
def publish(ctx, dry_run: bool):
    use_case = PublishUseCase(Packager(), PublishClient(ctx.obj["api_client"]))
    manifest, result = use_case.validate(Path.cwd())
    if not result.valid:
        print_errors(result.errors); raise SystemExit(1)

    bundle = use_case.package(Path.cwd(), manifest)
    print_panel(f"Name: {manifest.name}\nVersion: {manifest.version}\nSize: {bundle.size}\nFiles: {bundle.file_count}")

    if dry_run:
        print_success("Dry run complete."); return

    if not click.confirm("Publish?"):
        raise SystemExit(0)

    use_case.publish(manifest, bundle)
    print_success(f"Published {manifest.name}@{manifest.version}")
```

---

## 5. 错误处理

| 异常 | 触发 | 用户提示 |
|------|------|---------|
| `ManifestNotFoundError` | 当前目录无 skill.json | "No skill.json found. Run 'skillhub init' first." |
| `ManifestValidationError` | skill.json 校验失败 | "Invalid skill.json: {errors}" |
| `VersionConflictError` | 409 响应 | "Version {v} already exists. Bump version in skill.json." |
| `NotLoggedInError` | 未登录 | "Not logged in. Run 'skillhub login' first." |
