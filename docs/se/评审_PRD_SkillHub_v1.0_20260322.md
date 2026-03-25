# Document Review: PRD_SkillHub_v1.0.md
> 评审日期：2026-03-22 | 文档版本：v1.0 | 评审人：AI 架构助手
> RTM 参照：`docs/se/Master_RTM.json`

---

## 1. 完整性评估（Completeness）

### 1.1 功能覆盖

| 缺失/不足项 | 位置 | 严重程度 | 建议 |
|------------|------|:-------:|------|
| `skillhub init` 无独立 US | US-103 验收标准提及但未单列 US；Q4 仍标 Open | 中 | 独立为 US-104，或明确合并入 US-103 描述 |
| 凭证存储方案矛盾 | US-601 写 `~/.skillhub/credentials.json`；8.5 写 "OS keyring (macOS Keychain)" | **高** | 统一为一种。建议：OS keyring 优先，fallback 到文件（加密） |
| 匿名下载 vs 认证下载规则不清 | US-701 提到 "匿名下载记录 ip_hash"；US-603 写 "未认证用户仅可浏览"；API 表标 "Y*" | **高** | 明确定义：匿名是否可下载？如可，哪些 Skill 可匿名下载？与 visibility 联动 |
| 错误处理/响应格式缺失 | 仅提及 409 Conflict（US-101），无标准 error response schema | 中 | 定义统一 `{code, message, details}` 错误响应格式，列出各端点关键错误码 |
| 无健康检查端点 | API 端点汇总中无 `/health` 或 `/readiness` | 中 | 添加 `GET /health`（Docker/K8s 就绪探针需要） |
| 无数据备份/恢复策略 | 8.x 技术考量中未提及 | 低 | Phase 1 可依赖 Docker volume + pg_dump，但应明确文档化 |
| 无监控/告警方案 | 整个 PRD 未提及可观测性 | 低 | Phase 1 至少应有结构化日志输出（JSON 格式），建议添加 NFR |
| 迁移策略缺失 | 现有团队 Skill 如何批量导入 SkillHub？ | 中 | Q9 提到 `skillhub index` 但标 Open，建议 Phase 1 提供基础 `skillhub import-local` |

### 1.2 非功能需求覆盖

| NFR ID | 需求描述 | 是否量化 | 架构响应 | 状态 |
|--------|---------|:-------:|---------|:----:|
| NFR-PERF-01 | API P95 < 500ms | Y | Redis 缓存 | Pass |
| NFR-PERF-02 | 全文搜索 < 200ms | Y | tsvector + GIN | Pass |
| NFR-PERF-03 | 包下载 < 2s | Y | MinIO 直连 | Pass |
| NFR-PERF-04 | CLI install E2E < 5s | Y | 异步校验 | Pass |
| NFR-AVAIL-01 | 月可用性 >= 99.5% | Y | 无架构响应 | **Fail** |
| NFR-SEC-01 | 全链路 HTTPS | Y (定性) | 8.5 提及 | Pass |
| NFR-SEC-02 | 包完整性校验 | Y | SHA256 | Pass |
| NFR-SEC-03 | 速率限制 | Y (100/30 req/min) | Redis 令牌桶 | Pass |
| ⚠️ 待补充 | 并发用户数 | N | 未提及 | **缺失** |
| ⚠️ 待补充 | 数据保留策略 | N | 未提及 | **缺失** |
| ⚠️ 待补充 | 可观测性（日志/指标/追踪） | N | 未提及 | **缺失** |

### 1.3 完整性总结

**评分：3.5/5** — 功能需求覆盖全面且验收标准清晰，但存在 2 处内部矛盾（凭证存储、匿名下载权限），NFR 量化不完整（缺少并发、保留策略、可观测性），错误处理和健康检查等生产就绪要素缺失。

---

## 2. 一致性评估（Consistency）

### 2.1 PRD 功能与架构组件映射

| PRD 功能/DR ID | 对应架构组件/子系统 | 映射状态 | 说明 |
|---------------|-----------------|:-------:|------|
| US-101~103 (注册发布) | SS-API + SS-CLI + SS-PKG + SS-STORE | 已映射 | |
| US-201~203 (搜索发现) | SS-API + SS-CLI + SS-WEB + SS-STORE | 已映射 | |
| US-301~306 (安装更新) | SS-CLI + SS-PKG + SS-API | 已映射 | |
| US-351~355 (依赖管理) | SS-DEP + SS-CLI + SS-API + SS-STORE | 已映射 | |
| US-501~502 (Claude 兼容) | SS-API | 已映射 | US-502 仅映射 SS-API，但实际需要 SS-PKG 参与格式转换 |
| US-601~603 (认证授权) | SS-AUTH + SS-CLI + SS-WEB | 已映射 | |
| US-701~702 (下载统计) | SS-API + SS-STORE + SS-WEB + SS-CLI | 已映射 | |

### 2.2 孤岛检查

| 类型 | 项目 | 说明 |
|------|------|------|
| 孤岛组件 | 架构图中的 "Compat Service" | 架构图绘制了独立的 Compat Service，但 PRD 中无对应独立 US，功能散落在 US-301/302/501 中。应明确其职责边界 |
| 孤岛组件 | 架构图中的 "Package Service" | 同上，作为独立 Service 出现但无 US 直接映射。建议在架构阶段明确这些是内部模块而非微服务 |
| 幽灵需求 | US-306 (卸载) vs US-354 (依赖感知卸载) | US-306 的验收标准无依赖检查，但 US-354 定义了依赖感知卸载。二者关系不明确：是 306 的增强版？还是独立功能？ |
| 一致性矛盾 | US-301 的 OR 归属 | US-301 归属 OR-2.1（发现与安装），但同时也是 OR-3.1（跨 Agent 兼容）的实现。RTM 中仅归属 OR-2.1 |

### 2.3 内部一致性矛盾

| 矛盾点 | 位置 A | 位置 B | 建议 |
|--------|--------|--------|------|
| **凭证存储** | US-601: `~/.skillhub/credentials.json` | 8.5 安全: OS keyring (macOS Keychain) | 统一方案，推荐 keyring 优先 |
| **匿名下载** | US-701: 匿名下载记录 ip_hash | US-603: 未认证用户仅浏览不可下载 | 明确策略：公开 Skill 可匿名下载？ |
| **US-301 OR 归属** | RTM: OR-2.1 | PRD 逻辑: 同时属于 OR-2.1 和 OR-3.1 | US-301 应双归属 |

---

## 3. 追溯性评估（Traceability — INCOSE）

### 3.1 追溯链完整性

> RTM 文件 `docs/se/Master_RTM.json` 已存在，以下基于实际 RTM 校验。

| DR ID | 对应子系统 SS | DS 条目存在 | 模块 MOD 指向 | IT 测试用例 | 状态 |
|-------|-------------|:-----------:|:------------:|:----------:|:----:|
| US-101 | SS-API, SS-CLI, SS-PKG, SS-STORE | N | N | N | 推断-Pass（PRD 阶段） |
| US-102 | SS-API, SS-CLI, SS-PKG, SS-STORE | N | N | N | 推断-Pass |
| US-103 | SS-PKG, SS-CLI | N | N | N | 推断-Pass |
| US-201 | SS-API, SS-CLI, SS-STORE | N | N | N | 推断-Pass |
| US-202 | SS-WEB, SS-API | N | N | N | 推断-Pass |
| US-203 | SS-WEB, SS-CLI, SS-API | N | N | N | 推断-Pass |
| US-301 | SS-CLI, SS-PKG, SS-API, SS-STORE | N | N | N | 推断-Pass |
| US-302 | SS-CLI, SS-PKG | N | N | N | 推断-Pass |
| US-303 | SS-CLI | N | N | N | 推断-Pass |
| US-304 | SS-CLI, SS-API | N | N | N | 推断-Pass |
| US-305 | SS-CLI | N | N | N | 推断-Pass |
| US-306 | SS-CLI | N | N | N | 推断-Pass |
| US-351 | SS-PKG, SS-API, SS-DEP, SS-STORE | N | N | N | 推断-Pass |
| US-352 | SS-CLI, SS-DEP, SS-API | N | N | N | 推断-Pass |
| US-353 | SS-CLI, SS-WEB, SS-DEP, SS-API | N | N | N | 推断-Pass |
| US-354 | SS-CLI, SS-DEP | N | N | N | 推断-Pass |
| US-355 | SS-DEP, SS-CLI, SS-API | N | N | N | 推断-Pass |
| US-501 | SS-API, SS-STORE | N | N | N | 推断-Pass |
| US-502 | SS-API | N | N | N | 推断-Pass |
| US-601 | SS-CLI, SS-AUTH | N | N | N | 推断-Pass |
| US-602 | SS-WEB, SS-AUTH | N | N | N | 推断-Pass |
| US-603 | SS-AUTH, SS-API | N | N | N | 推断-Pass |
| US-701 | SS-API, SS-STORE | N | N | N | 推断-Pass |
| US-702 | SS-WEB, SS-CLI, SS-API, SS-STORE | N | N | N | 推断-Pass |

### 3.2 接口需求（IR）覆盖

| 子系统对 | IR 存在 | 协议已定义 | 时序约束 | 状态 |
|---------|:-------:|:--------:|:-------:|:----:|
| SS-CLI ↔ SS-API | N (隐含 REST) | 隐含 | N | **Fail** |
| SS-WEB ↔ SS-API | N (隐含 REST) | 隐含 | N | **Fail** |
| SS-API ↔ SS-STORE | N | N | N | **Fail** |
| SS-API ↔ SS-AUTH | N | N (隐含 OIDC) | N | **Fail** |
| SS-CLI ↔ SS-AUTH | N | N | N | **Fail** |
| SS-API ↔ SS-DEP | N | N | N | **Fail** |
| SS-CLI ↔ SS-PKG | N | N | N | **Fail** |

### 3.3 追溯总结

**追溯链健康度：3/5** — OR→DR 链完整（6 OR → 24 DR 全覆盖），DR→SS 映射已在 RTM 中建立。但 DS 层和 IR 层为空（PRD 阶段预期），需在架构设计阶段完成：
- 缺失 DS: 24 条 DR 均未拆解为 DS
- 缺失 IR: 7 对子系统接口均无正式定义
- 缺失测试用例: 全部（PRD 阶段正常）

---

## 4. 架构专项评估

### 4.1 子系统划分

| 子系统 | 职责描述 | 职责单一性(1-5) | 边界清晰度(1-5) | 问题/建议 |
|--------|---------|:--------------:|:--------------:|---------|
| SS-API | Skill CRUD、搜索、统计、marketplace 生成 | 3 | 4 | 职责偏多，架构图又细分为 Skill/Package/Compat 三个内部 Service，但 PRD 未明确边界 |
| SS-CLI | 全部 CLI 命令 + Agent 检测 + 安装器 | 4 | 4 | 合理。注意 CLI 内部也需分层（命令层/服务层/IO 层） |
| SS-WEB | Marketplace UI + 详情页 + 登录 | 5 | 5 | 清晰，纯展示层 |
| SS-PKG | 打包/解包 + 格式校验 + 转换 | 5 | 4 | 合理。是 SS-API 和 SS-CLI 的共享库 |
| SS-DEP | DAG 解析 + semver + 冲突检测 | 5 | 5 | 职责单一且边界清晰，设计合理 |
| SS-AUTH | OIDC 验证 + RBAC | 5 | 5 | 合理，Keycloak 封装 |
| **SS-STORE** | PG + MinIO + Redis | **2** | **2** | **问题：三种完全不同的存储技术合并为一个"子系统"，违反职责单一。建议拆分或重定义为"基础设施层"** |

### 4.2 接口完整性

| 接口 | 协议 | 同步/异步 | 文档状态 | 风险 |
|------|------|:--------:|:-------:|:----:|
| CLI → API | REST/HTTPS | 同步 | API 端点已列出(14.3) | 低 |
| Web → API | REST/HTTPS | 同步 | 同上 | 低 |
| API → PostgreSQL | SQLAlchemy ORM | 同步 | 数据模型已定义(8.3) | 低 |
| API → MinIO | S3 API | 同步 | 仅提及 presigned URL | 中 |
| API → Redis | Redis protocol | 同步 | 仅提及缓存用途 | 中 |
| API → Keycloak | OIDC/REST | 同步 | 仅提及 JWT 验证 | 中 |
| CLI → Keycloak | Device Auth Grant | 异步轮询 | US-601 有流程描述 | 低 |

### 4.3 ADR 质量

| ADR ID | 问题描述 | 备选方案数 | 决策依据充分 | 质量评价 |
|--------|---------|:---------:|:-----------:|:-------:|
| ⚠️ 待补充 | 为何选 FastAPI 而非 Django/Flask/Litestar？ | 0 | N | **缺失** |
| ⚠️ 待补充 | 为何选 Click 而非 Typer（更现代的 CLI 框架）？ | 0 | N | **缺失** |
| ⚠️ 待补充 | 为何选 PostgreSQL FTS 而非 Elasticsearch/MeiliSearch？ | 0 | 部分（8.2 有简述） | **不足** |
| ⚠️ 待补充 | 为何 SS-PKG 使用 tar.gz 而非 zip/wheels？ | 0 | 部分（8.2 有简述） | **不足** |
| ⚠️ 待补充 | 依赖解析引擎自建 vs 复用 pip/npm 解析逻辑？ | 0 | N | **缺失** |

### 4.4 技术栈风险

| 技术组件 | 版本 | 版本是否锁定 | 风险描述 | 严重程度 | 建议 |
|---------|------|:-----------:|---------|:-------:|------|
| FastAPI | 0.115+ | 半锁定 | FastAPI 仍处活跃迭代，0.115→1.0 可能有 breaking change | 低 | Pydantic v2 已稳定，风险可控 |
| SQLAlchemy | 2.0+ | 半锁定 | 稳定 | 低 | |
| React | 19 | 锁定 | 稳定 | 低 | |
| Keycloak | 24.0 | 锁定 | Quarkus 版，配置方式与旧版不同 | 低 | 提供 realm-export.json 可缓解 |
| python-jose | latest | **未锁定** | 维护已减缓，社区推荐 PyJWT 或 joserfc | **中** | 改用 PyJWT + cryptography，或 authlib |
| **自建依赖解析器** | N/A | N/A | DAG 拓扑排序 + semver 范围匹配 + 冲突解析是复杂算法 | **中** | 建议复用 `packaging.SpecifierSet` + `graphlib.TopologicalSorter` |

### 4.5 演进路径

Phase 1→2→3 拆分边界合理。潜在问题：
- `skills.visibility` 字段 Phase 1 未使用（Q3 Open），建议预留默认 `public`
- 单体 FastAPI → 微服务演进路径未规划
- API 版本策略缺失（`/api/v1/` 无 v2 迁移计划）

---

## 5. NASA SE 合规性

| # | 检查项 | 状态 | 说明 |
|:-:|--------|:----:|------|
| 1 | 需求从利益相关者需要出发 | Pass | 4 类用户画像明确，痛点清晰 |
| 2 | 需求可追溯到更高层目标 | Pass | 6 OR → 24 DR，RTM 已建立 |
| 3 | 需求可测试/验证 | Pass | 每个 US 有验收标准 |
| 4 | 需求无内部矛盾 | **Fail** | 凭证存储矛盾、匿名下载权限矛盾 |
| 5 | 需求是必要的（无镀金） | Pass | Phase 1 范围精简，Out of Scope 明确 |
| 6 | 接口需求已识别 | **Fail** | 无 IR 文档，子系统间接口仅隐含 |
| 7 | 验证方法已定义 | Fail（PRD 阶段正常） | RTM 中有 verification_method 但无具体测试用例 |
| 8 | 验证覆盖所有需求 | Fail（PRD 阶段正常） | 待 DS/详细设计阶段补充 |
| 9 | 测试用例已评审 | Fail（PRD 阶段正常） | 待测试设计阶段 |
| 10 | 风险已识别和管理 | Pass | 6 项风险 + 缓解措施 |
| 11 | 技术选型有依据 | **部分 Pass** | 8.2 有选型理由列但无 ADR，缺少备选方案分析 |
| 12 | 配置管理已规划 | Pass | Git + Docker Compose + Alembic 迁移 |
| 13 | 变更管理流程 | 推断-Pass | PRD 版本号 + 文档状态字段存在 |
| 14 | 利益相关者评审 | **Pending** | PRD 自检清单标注 "待评审确认" |
| 15 | 成功指标可度量 | Pass | HEART 框架 + 6 项技术指标均量化 |

---

## 6. 综合建议

### Must-fix（阻塞性问题）

1. **修复凭证存储矛盾**：US-601 写 `~/.skillhub/credentials.json`，8.5 写 OS keyring。必须统一。推荐 `keyring` 库优先，fallback 到文件（权限 600）。
2. **明确匿名下载权限策略**：US-701 暗示匿名下载，US-603 排除匿名下载。建议：公开 Skill 元数据匿名可浏览，下载需认证（至少 VIEWER）。

### Should-fix（重要改进）

3. **添加健康检查端点**：`GET /health` 返回 DB/MinIO/Redis 连通性。
4. **统一 US-306 和 US-354 关系**：US-306 标注为"基本卸载"，US-354 标注为"US-306 的依赖增强"。
5. **补充 ADR 占位**：ADR-001~005（FastAPI/Click/PG FTS/tar.gz/依赖解析器）。
6. **python-jose → PyJWT**：维护活跃度更高。
7. **SS-STORE 重定义**：重命名为"基础设施层"或拆分为三个独立子系统。
8. **Phase 1 工期细化**：W1-W3 聚焦 P0（API+CLI+Auth），W4 聚焦 P1（依赖引擎+Web）。

### Nice-to-have（优化建议）

9. 添加 CORS 配置说明。
10. 添加可观测性 NFR（结构化日志 + request_id）。
11. 添加 API 版本策略说明。
12. `skillhub outdated` 纳入 Phase 1。

### 不建议改动

13. 不建议扩展支持更多 Agent 平台。
14. 不建议 Phase 1 引入 Elasticsearch。
15. 不建议微服务拆分。
16. 不建议支持 Hook/MCP Server 分发。

---

## 7. 评审结论

| 维度 | 评分（1-5） | 关键发现 |
|------|:---------:|---------|
| 完整性 | **3.5** | 功能覆盖全面，2 处内部矛盾，NFR 不完整 |
| 一致性 | **3** | 凭证矛盾、匿名下载矛盾、US-306/354 关系不明 |
| 追溯性 | **4** | OR→DR→SS 完整，DS/IR 缺失但 PRD 阶段预期 |
| 架构合理性 | **3.5** | 子系统整体合理但 SS-STORE 粗糙；ADR 缺失 |
| 技术风险 | **3.5** | python-jose 风险、自建依赖解析器复杂度 |
| **综合** | **3.5** | PRD 质量整体良好，竞品分析深入 |

**建议决策**：**修复后可进入架构设计阶段** — 需先修复 2 项 Must-fix，处理 Should-fix #4/#5/#7 后进入系统架构设计和 DS 拆解。
