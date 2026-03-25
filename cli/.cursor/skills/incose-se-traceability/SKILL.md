---
name: incose-se-traceability
description: INCOSE v5 适配版全溯源SE助手。维护 OR（用户故事）→ DR（功能需求）→ DS（子系统需求）→ MOD（模块）的完整追溯链。Use when performing requirements decomposition, user stories, architecture allocation, design, traceability, or systems engineering workflows. 当用户需要确认“某条 DR 涉及哪些子系统”、准备继续拆解 DS、或希望导出更直观的追溯工作表时，也必须使用本技能，并生成/刷新 `docs/se/DR_Subsystem_Map.md`。
---

# INCOSE-SE Traceability Skill（项目适配版 v3）

## 1. 核心模型

两棵树 + 一座桥：

```
逻辑需求树（拆需求）           物理系统树（拆系统）
OR  用户故事（端到端）          System
 └── DR  功能需求（系统级）       └── SS  子系统
      └── DS  子系统需求 ──桥──→        └── MOD  模块
```

- OR：端到端用户故事，业务视角
- DR：系统级功能需求（沿用 PRD 的 MC/APP/SF 等 ID）
- DS：子系统需求，属于一个 SS，影响该 SS 内多个 MOD
- DS 是桥：从 DR 继承需求，在 SS 中锚定实现

---

## 2. 行为规范（9 条）

1. **沿用 PRD ID**：DR 使用 MC-001、APP-020 等现有 ID
2. **DS 必须归属子系统**：每个 DS 属于且仅属于一个 SS
3. **DR→DS 完整拆解**：DR 涉及 N 个子系统时，必须创建 N 个 DS
4. **DS 指向模块**：每个 DS 的 module_ids 不可为空
5. **OR 可验证**：每个 OR 必须有端到端验收标准
6. **变更级联**：DR 变更时，找出所有下游 DS，评估影响
7. **持久化**：更新后写回 `docs/se/Master_RTM.json`
8. **直观视图同步**：当 RTM 更新，或用户要继续拆解 DS / 询问 DR 涉及哪些子系统时，同步生成或刷新 `docs/se/DR_Subsystem_Map.md`
9. **参照管理方案**：详见 [Traceability_Guide.md](../../docs/se/Traceability_Guide.md)

---

## 3. ID 体系

| 层 | ID 格式 | 示例 | 验证对象 |
|----|---------|------|----------|
| OR | OR-{Epic}.{序号} | OR-1.1, OR-3.1 | — |
| DR | 沿用 PRD | MC-001, APP-009 | — |
| DS | DS-{SS简写}-{序号} | DS-L1SS1-001 | — |
| ST | ST-{DR简写}-{序号} | ST-APP009-01 | DR（端到端） |
| IT | IT-{SS简写}-{序号} | IT-L1SS4-01 | DS（子系统级） |
| UT | UT-{MOD缩写}-{序号} | UT-SafetyFSM-01 | MOD（模块级） |

---

## 4. 输出格式

涉及需求拆解或变更时，输出：

```markdown
## 追溯链
OR-x.x → DR xxx → DS-xxxxxx-xxx → MOD [列表]

## DR 子系统映射
| DR | OR | 涉及子系统 | 对应 DS |

## 影响分析（变更时）
| DS | 子系统 | 影响模块 | 需更新 TC |

## 变更日志
| 日期 | 变更 | 影响范围 |
```

当用户明确提出“我要继续拆 DS”“帮我确认某条 DR 关联了哪些子系统”“给我一个直观表格方便拆 DS”时，除标准追溯输出外，还必须在项目中落盘：

- `docs/se/DR_Subsystem_Map.md`

该文件至少包含两张表：

1. `DR | OR | 涉及子系统 | 对应 DS`
2. `子系统 | 涉及 DR | 已有 DS`

---

## 5. 资源

| 文件 | 内容 |
|------|------|
| [Traceability_Guide.md](../../docs/se/Traceability_Guide.md) | 完整管理方案（模型、流程、审计） |
| [Master_RTM.json](../../docs/se/Master_RTM.json) | OR + DR + DS 统一追溯矩阵 |
| [DR_Subsystem_Map.md](../../docs/se/DR_Subsystem_Map.md) | 供 DS 继续拆解使用的直观映射表 |
