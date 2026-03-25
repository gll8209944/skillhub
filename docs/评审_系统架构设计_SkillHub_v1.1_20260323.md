# 架构评审问题记录 — SkillHub 系统架构设计 V1.1

| 评审类型 | 文档评审 (DOC-REV) |
|---------|-------------------|
| **目标文档** | `docs/系统架构设计_SkillHub_v1.1.md` |
| **基线 PRD** | `docs/PRD_SkillHub_v1.1.md` |
| **追溯矩阵** | `docs/se/Master_RTM.json` |
| **评审日期** | 2026-03-23 |
| **评审人** | 架构评审 AI |
| **评审状态** | Review-Fixed |

---

## 一、评审摘要

本轮评审聚焦 `PRD v1.1` 的 7 项增量整改需求，重点检查：

1. 架构正文是否完整响应 `US-702A / US-702B / US-701A / NFR-ICR-001 / NFR-PERF-001 / NFR-TEST-001 / NFR-SEC-001`
2. `Master_RTM.json` 与 `系统架构设计 V1.1` 是否一致
3. 子系统职责、接口边界、门禁策略和内部受控写入口是否可实施

首轮评审发现：

- **Must-fix**：2 项
- **Should-fix**：5 项
- **Nice-to-have**：3 项

经修复后，复审结果已达成：

- **Must-fix = 0**
- **Should-fix = 0**
- **Nice-to-have = 0**

---

## 二、首轮评审发现

### 2.1 Must-fix

| 编号 | 问题 | 影响 | 修复动作 |
|------|------|------|---------|
| M-01 | `Master_RTM.json` 中 `US-702B`、`US-701A`、`NFR-TEST-001` 的子系统映射未完全对齐架构与 PRD | OR→DR→SS 追溯链不完整，后续拆解与责任分配会遗漏 SS-AUTH / SS-API | 更新 `rtm_rows.subsystems`，并补齐对应 DS |
| M-02 | `architecture_docs.system_architecture` 与 `review` 仍指向旧版架构文档/评审记录 | 工具链与人工入口会打开过期文档，P2 台账与正文不一致 | 将 `architecture_docs` 指针更新为 `V1.1` 架构与本评审记录 |

### 2.2 Should-fix

| 编号 | 问题 | 影响 | 修复动作 |
|------|------|------|---------|
| S-01 | CLI E2E、RBAC E2E、趋势 API 的量化门禁/性能阈值未完整落在架构文档中 | 与 PRD 成功指标对照不够直接 | 新增 SLO / Gate 量化表 |
| S-02 | “合并前发现问题” 与 Nightly/Release Gate 的执行层级语义存在歧义 | 读者可能误解为每个 PR 必跑重型 E2E | 在架构中明确门禁层级解释 |
| S-03 | 内部写入口标题存在 Markdown 反引号错误 | 文档渲染与引用体验受影响 | 修正文档格式 |
| S-04 | `recharts`、`framer-motion`、`pytest` 版本使用 `latest` | 复现与 CI 稳定性风险 | 改为主版本或明确范围 |
| S-05 | 内部受控写入口缺少可实施的信任根说明 | 实现阶段安全设计容易失焦 | 增补内部 client / scope / allowlist 身份模型 |

### 2.3 Nice-to-have

| 编号 | 问题 | 影响 | 修复动作 |
|------|------|------|---------|
| N-01 | `SS-QA` 与其他子系统的测试态交互只在正文描述，未形成显式交互视图 | 质量子系统边界不够直观 | 新增质量子系统交互表，并补充 RTM `IR-QA-*` |
| N-02 | 架构追溯表未并列 `PRD-1.1-xxx` | 与整改任务台账联动性稍弱 | 追溯矩阵补上 PRD 项编号 |
| N-03 | v1.1 增量行与基线内容混合，扫读成本偏高 | 增量实现焦点不够突出 | 新增 `v1.1` 增量视图 |

---

## 三、修复记录

### 3.1 文档正文修复

| 修复项 | 位置 | 结果 |
|--------|------|------|
| 量化门禁与 SLO 落地 | `系统架构设计_SkillHub_v1.1.md` §3、§10 | 已补充 CLI E2E、RBAC E2E、趋势 API 的量化约束 |
| 门禁层级语义澄清 | `系统架构设计_SkillHub_v1.1.md` §10.2、§10.3 | 已明确 PR / Nightly / Release 的职责边界 |
| 内部调用身份模型 | `系统架构设计_SkillHub_v1.1.md` §6.4.1 | 已补充独立 confidential client + scope 方案 |
| RBAC 场景数量 | `系统架构设计_SkillHub_v1.1.md` §8.4 | 已扩展为 8 类关键越权场景 |
| 技术组件版本钉扎 | `系统架构设计_SkillHub_v1.1.md` §12 | 已将 `latest` 改为明确版本范围 |
| 增量追溯视图 | `系统架构设计_SkillHub_v1.1.md` §14 | 已并列 `PRD-1.1-xxx` 与 DR/NFR |

### 3.2 RTM / 映射表修复

| 修复项 | 文件 | 结果 |
|--------|------|------|
| `US-702B` 增补 `SS-AUTH` | `docs/se/Master_RTM.json` | 已补充 `DS-AUTH-006` |
| `US-701A` 增补 `SS-AUTH` | `docs/se/Master_RTM.json` | 已补充 `DS-AUTH-007` |
| `NFR-TEST-001` 增补 `SS-API` | `docs/se/Master_RTM.json` | 已补充 `DS-API-012` |
| `architecture_docs` 指针更新 | `docs/se/Master_RTM.json` | 已指向 `V1.1` 架构文档与本评审记录 |
| `IR-QA-*` 交互补充 | `docs/se/Master_RTM.json` | 已补充 `IR-QA-API`、`IR-QA-AUTH`、`IR-QA-INFRA` |
| 直观映射表同步 | `docs/se/DR_Subsystem_Map.md` | 已同步 `SS-AUTH` / `SS-API` 增量映射 |

---

## 四、复审验证

### 4.1 Must-fix 复审

| 编号 | 修复状态 | 验证结果 |
|------|---------|---------|
| M-01 | ✅ 已修复 | `Master_RTM.json` 已与架构正文及 PRD v1.1 对齐，相关 DS 已补齐 |
| M-02 | ✅ 已修复 | `architecture_docs.system_architecture` 与 `review` 已指向 `V1.1` 文档 |

### 4.2 Should-fix 复审

| 编号 | 修复状态 | 验证结果 |
|------|---------|---------|
| S-01 | ✅ 已修复 | 架构中已加入量化阈值与门禁对齐表 |
| S-02 | ✅ 已修复 | 已明确“合并前”在本架构中的门禁解释 |
| S-03 | ✅ 已修复 | Markdown 符号错误已清除 |
| S-04 | ✅ 已修复 | 相关技术组件已使用明确版本范围 |
| S-05 | ✅ 已修复 | 已补充内部调用身份模型，具备可实施性 |

### 4.3 Nice-to-have 复审

| 编号 | 修复状态 | 验证结果 |
|------|---------|---------|
| N-01 | ✅ 已修复 | 架构正文与 RTM 已显式呈现 `SS-QA` 交互 |
| N-02 | ✅ 已修复 | 追溯矩阵已补充 `PRD-1.1-xxx` |
| N-03 | ✅ 已修复 | 已新增 `v1.1` 增量视图，扫读成本下降 |

---

## 五、复审结论

| 项目 | 结果 |
|------|------|
| Must-fix | **0** |
| Should-fix | **0** |
| Nice-to-have | **0** |
| RTM 一致性 | ✅ |
| PRD v1.1 映射完整性 | ✅ |
| 架构可进入下一阶段 | ✅ |

**评审结论**：通过。`系统架构设计_SkillHub_v1.1.md` 已与 `PRD_SkillHub_v1.1.md`、`Master_RTM.json` 及 `DR_Subsystem_Map.md` 达成一致，阻塞性问题已清零，可作为后续详细设计、实现与门禁的架构基线。

---

## 六、归零说明

本次“归零”指：

1. 首轮评审中登记的 Must-fix / Should-fix / Nice-to-have 均已有明确修复动作。
2. 修复结果已同步到正文、RTM 台账和直观映射表，而非只停留在评审报告中。
3. 当前不存在阻塞进入后续阶段的已知架构问题。
