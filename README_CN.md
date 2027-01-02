# ZCode Pipeline

[English](README.en.md) · [Русский](README.ru.md) · [中文](README_CN.md) · [返回简要 README](README.md)

面向 [ZCode](https://z.ai) 的多智能体开发流水线。自 v2.0 起所有系统提示词与协调规则均为英文（English Core），而智能体以用户语言沟通并书写项目工件，协议令牌永不翻译：通过一组专职子智能体，把用户的原始需求转化为一条经过验证、正式验收的变更——强制执行需求简报、架构设计、任务分解、按任务分配的评审与 QA 门禁以及持续更新的知识库。智能体回复的固定标题以英文定义，但可能以用户语言输出；流水线按位置与结构识别这类区块。

## 解决什么问题

| LLM 智能体的典型问题 | 流水线的强制约束 |
|---|---|
| 猜测含糊的需求 | **Briefer（需求访谈）** 通过多轮交互式提问产出完整简报；后续智能体没有简报一律拒绝启动 |
| 不做设计直接写码 | **Architect（架构师）** 产出设计方案，*并向后续所有智能体下达强制性建议* |
| 产出模糊的巨型任务 | **Tech Lead（技术负责人）** 分解出边界清晰、带契约的任务；**Tech Writer（技术撰稿人）** 生成自包含的任务文件（内联规则、目标形态、验收标准） |
| 不跑测试就宣称"测试通过" | **Developer（执行者）** 必须用真实命令输出证明每一条声明；评审者独立复核 |
| 给自己的工作盖橡皮章 | 每项任务必经只读 **Goal（目标）** 评审，并在任务分配流程包含时执行 **Security（安全）**、**Code（代码）** 与 **QA** 门禁（Security 在风险触发时），循环直至*完全*通过（连 NIT 级别的发现也必须修复） |
| 接受半成品 | **QA**（当流程分配该门禁时）真实运行测试（并可补充自己的测试）；**史诗验收模式下的 Goal 评审**将初始数据与最终产物逐项对照，给出 `ACCEPTED`/`REJECTED` |
| 下个会话就全忘了 | **Summarizer（总结者）** 把每个已验收的史诗蒸馏进活文档（`.ai/docs/`），供下个史诗的智能体阅读 |
| 无视项目规范 | **Initializer（初始化器）** 按技术栈抓取当前最佳实践到 `.ai/guides/`，并接入项目 `AGENTS.md`；初始化时交互式提议将流水线工作文件排除在仓库之外（全局或本地 git ignore，由用户选择） |

## 工作原理

```
/init-project（每个项目一次）
      │
      ▼
初始化器 → 需求访谈 → 架构师 → 技术负责人 → 技术撰稿人 → 执行者
      │                                                        │
      │               按任务分配的门禁，循环直至完全通过：
      │               Goal（每项任务）∥ Security（风险）→ Code、QA 按分配
      │                                                        ▼
      │                     史诗验收（ACCEPTED）→ 总结者 → 提交
```

- **主智能体负责协调**：调度子智能体、把他们的提问块交互式渲染给用户（多选 + 自由输入）、维护任务状态；只有主智能体可以提交代码。
- **`pipeline` 技能**承载协调规则，按需加载（"跑一下流水线"、提及流水线阶段、或在含 `.ai/` 产物的项目中工作时触发）。
- **升级机制（Escalation）**：被卡住的智能体返回结构化标记 `!!! ESCALATION !!!`；协调者将其路由给技术负责人顾问，并把约束性决议送回。每个智能体每个任务最多一次升级——瞎猜即违反流程。
- **阶段门禁**写入每个智能体的提示词：没有简报 → 没有架构；没有分解 → 没有任务；已分配的评审门禁未全部通过 → 没有 QA；没有 `ACCEPTED` → 没有提交。
- **模型**：默认每个智能体都使用当前会话的模型；如需为单个智能体指定模型与推理强度，请在 ZCode → Settings → Subagents 中设置。

## 15 个智能体

| 智能体 | 职责 | 产出 / 结论 |
|---|---|---|
| `initializer` | 阶段 0：识别/询问技术栈，收集当前最佳实践，交互式提议将流水线工作文件排除在仓库之外 | `.ai/guides/{tech}.md`、项目 `AGENTS.md` |
| `briefer` | 通过提问把任意原始需求变成最终简报 | `.ai/briefs/{epic}-brief.md` |
| `architect` | 设计方案；向后续智能体给出强制建议 | `.ai/architecture/{epic}-architecture.md` |
| `tech-lead` | 分解为边界清晰的任务（不写任务文件）；裁决升级 | `.ai/decomposition/{epic}-decomposition.md` |
| `tech-writer` | 依据分解生成自包含的任务文件 | `.ai/tasks/{epic}/{NN}-{name}-{date}.md` + `INDEX.md` |
| `developer` | 严格按任务文件实现；动码前必须 Phase 0；诚实验证 | 报告 + 状态 `implemented` |
| `security-review` | 只报告真实可利用的风险，须附证据 | `PASS / PASS_WITH_WARNINGS / FAIL / NEEDS_MORE_CONTEXT` |
| `goal-review` | 将每个验收标准追溯到证据；捕捉范围蔓延；在史诗验收模式下完成史诗终审 | `GOAL_MET / GOAL_PARTIALLY_MET / GOAL_NOT_MET / NEEDS_CONTEXT`；`ACCEPTED / REJECTED` + 退回阶段 |
| `code-review` | 正确性、边界情况、规范、diff 卫生、测试完整性 | `APPROVE / REQUEST_CHANGES / NEEDS_DISCUSSION` |
| `qa` | 评审测试覆盖、真实运行检查、可补写自己的测试 | `QUALITY_PASSED / QUALITY_FAILED / BLOCKED` |
| `summarizer` | ACCEPTED 之后：把史诗蒸馏进知识库 | `.ai/docs/` wiki + 编年史 + `INDEX.md` |
| `analyst` | 分析轨道：综合各专家审计并按代码验证 | `.ai/analysis/{epic}-{date}/REPORT.md` + 桥接 |
| `spec-designer` | 流水线之外的交互式规格设计：引导式设计对话，已采纳的决策立即记录 | `.ai/designs/{slug}/DESIGN.md + DECISIONS.md` |
| `ui-designer` | 面向界面相关工作的结构化 UI 概念文档，仅按明确请求启动 | `.ai/designs/{slug}/CONCEPT.md` |
| `janitor` | 史诗结束后的清理：一次性构建产物、缓存与项目 docker 对象，栈无关；每次运行都经过 dry-run 计划与所有者明确确认的门禁 | coordination 事件（`type=janitor`） |

## 产物与状态

每个项目都会留下 `.ai/` 轨迹：`briefs/ · architecture/ · decomposition/ · tasks/{epic}/ (+INDEX.md) · reviews/ · qa/ · designs/ · guides/ · docs/`（知识库：`wiki/{component}.md`、`epics/{epic}-{date}/REPORT.md`、`INDEX.md`、`manual-checklist.md`、`manual-checklist-archive.md`）。

任务生命周期：`created → in_progress → implemented → reviewed → tested → accepted | rejected`。

wiki 具有权威性但可验证：页面带有"已在某 commit 验证"戳记，并要求读者将断言与实际代码复核。

## 命令

| 命令 | 作用 |
|---|---|
| `/init-project` | 项目的第 0 阶段。空项目：交互式选择技术栈（主流栈、多选、自由输入）。已有项目：从清单和 linter 配置识别技术栈并确认。按每项技术抓取当前最佳实践到 `.ai/guides/`，并生成/更新项目 `AGENTS.md`（基础规则 `source=file\|embedded`，个性化信息以交互方式询问）。交互式提议将流水线工作文件排除在仓库之外（全局或本地 git ignore，由用户选择）。幂等可重复初始化。 |
| `/analyze "<项目或功能>"` | **不写代码**的深度专家分析：简报（track: analysis）→ 按焦点并行专家审计 → 经验证、按优先级排序的综合报告 → 可选桥接进入开发流水线。 |
| `/spec-design "<主题>"` | **不写代码**的交互式规格设计：引导式设计对话；已采纳的决策立即记录；设计持久化到 `.ai/designs/{slug}/`（活的设计文档 + 只增决策日志）；可在后续会话中继续。 |
| `/ui-design "<主题>"` | 面向界面相关工作的结构化 UI 概念文档（UX 流程、组件、样式令牌、设计理由），持久化到同一设计目录；仅在用户明确请求时启动；诚实的预期——概念文档，而非渲染图形。 |
| `/self-test` | 流水线自身的回归测试：23 项契约探针——智能体契约（响应格式、阶段门禁、结论、分析轨道、桥接简报、分配流程、结论绑定）与三项机械检查（SessionStart 钩子、清理扫描器、`check_flow.py` 守卫）→ 生成 PASS/FAIL 报告。 |
| `/pipeline-status` | 流水线实时状态：来自 state 文件的活跃史诗、当前阶段与下一步、未闭合循环、未完成任务、消耗 vs 预算、近期指标。 |
| `/pause` | 流水线的计划暂停：不再启动新的子智能体，等待运行中的排空（drain），把计划暂停记录到史诗 state 文件（排空前先写 crash-safe 标记），并附上逐字恢复配方停止。 |
| `/pipeline-resume` | 在新会话中从已记录的计划暂停恢复流水线：读取暂停小节，与台账核对（任何分歧都上报所有者），从恢复提示继续。 |
| `/handoff "<事件>"` | 将重要事件或继续点（讨论、被中断的非史诗工作、流水线之外的所有者决策）记录到流水线的 coordination state；不带参数时命令先起草该行并等待确认。 |
| `/janitor` | 按需清理一次性构建产物、缓存与项目 docker 对象，须经过两步确认门禁（先给出含重建成本的 dry-run 计划，仅在您明确确认后才执行）。 |
| `/fast "<小改动>"` | fast-track 轨道：简报 → 执行者 → code 评审（触发风险因子——加密/输入/文件/网络/依赖/认证——时追加 security 评审）→ 提交。适用于小而可回退的修改（1–2 个文件、无新契约）。 |
| `/git-status` | 只读的仓库快照：分支、已暂存/未跟踪/冲突文件、相对上游的领先/落后、最近提交——不做任何修改。 |
| `/git-commit` | 规划暂存、提出提交信息建议（Conventional Commits 或仓库现有风格），经你明确确认后才提交；从不强行添加被忽略的文件。 |
| `/git-pull` | 按 `pull.rebase` 决定的策略同步分支（不写入、不覆盖配置）；分叉历史需确认；冲突交给 `/git-resolve`。 |
| `/git-push` | 展示将要推送的内容（提交、diffstat）后发布提交；每次都需明确确认；落后于远端时转交 `/git-pull`。 |
| `/git-fetch` | 只读同步远端（`git fetch --prune`）——仅更新远程跟踪引用，不碰工作区；随后转交 `/git-pull`。 |
| `/git-rebase` | 通过可评审的 todo 计划（`GIT_SEQUENCE_EDITOR`）变基到默认分支基点；拒绝改写已发布历史。 |
| `/git-squash` | 把未推送的提交分组、压缩成干净的提交（soft reset 或 todo 计划）；已发布提交没有明确 override 时拒绝操作。 |
| `/git-push-force` | 仅使用 `--force-with-lease` 强推，且先做一次新的 fetch；main/master 上没有列明将丢失提交的明确 override 时直接拒绝。 |
| `/git-resolve` | 解决合并/变基冲突：仅自动处理空白与 import 块，其余逐块提出建议，随后运行测试与 lint。 |
| `/git-undo` | 以安全方式撤销最近一次变更：unstage、restore、soft reset、中止合并——每个变体单独确认；已发布提交用 `git revert`。 |
| `/git-stash` | 以命名方式贮藏工作区改动，之后恢复或删除；pop 冲突交给 `/git-resolve`，drop 仅在确认后执行。 |
| `/git-branch` | 创建、重命名、查看、删除分支；删除默认用 `-d` 并列出未合并提交；拒绝删除 main/master。 |

自然语言同样有效："初始化项目"、"分析一下项目……"、"跑一下流水线：……"。

## 流程可靠性

- **知识库阅读回执**：每个智能体的结果回复都以回执结尾——打开了哪些知识库页面、应用了哪条不变量、哪些内容被发现错误或过时；按阶段记入史诗 state 文件并汇入史诗编年史，页面仅在断言与代码核对后才修正。
- **Per-task flows（按任务流程）**：每项任务都带有从分解复制的分配流程（执行者、风险触发、code 评审、QA）；门禁按确定性规则推导——每项任务必经 Goal 评审，风险触发时执行 Security 评审，Code 评审与 QA 按分配执行；强制性的任务校验（检查 9）将流程与分解核对，`check_flow.py` 守卫机械校验流程记录、流程快照与台账；文档类任务以技术撰稿人的执行者模式运行；评审结论携带 `**Verdict binding:**` 行（轮次、树指纹、史诗、任务、结论），并按任务与轮次保留归档副本；底线——执行者 → 每项任务的 goal 评审 → 史诗终审验收——永不打折，未分配的阶段永不运行。
- **史诗状态文件**（`.ai/state.md`）：实时状态——阶段、下一步、未闭合的评审循环、token 消耗——每步更新。插件的 SessionStart 钩子会在新会话打开时提醒未完成的工作。
- **史诗分支**：每个开发史诗在各自的 `{type}/{slug}` 分支（`feature/`、`fix/`、`docs/`、`refactor/`、`chore/`）中进行，仅在史诗验收给出 `ACCEPTED` 且用户明确选择合并后合入 `main`：干净回滚、并行史诗。
- **DAG 允许处的并行**：独立任务并发执行；分配的门禁在流程允许处并行（Goal 与 Security 并行，Code 在其后，QA 在所有已分配的评审门禁之后）。
- **提示词 lint**：validate_prompts.py 校验每个智能体提示词的必备章节（升级协议、严重违规、结论格式）——损坏的提示词会让构建失败。
- **消耗指标与预算**：各阶段 token 消耗写入 state，并按史诗累积到 `.ai/metrics.md`；每个完整流水线（full）史诗有预算（默认 100M），fast-track、analysis 轨道与设计会话在 pipeline 技能中各有默认值——70% 预警，100% 停下询问。
- **多史诗**：每个史诗独立 state 文件（`.ai/state/{epic}.md`）加队列；同时只有一个活跃史诗，仅在阶段边界切换，各自使用独立分支。
- **分析→开发桥接**：analyst 为可立项的发现保存现成的 draft-brief（`.ai/briefs/{slug}-draft.md`），分析之后一步即可启动流水线。

## Fast-track（小改动）

阶段执行遵循为每项任务分配的流程——不允许任意跳过。每项任务都带有分配流程：每项任务必经 Goal 评审，风险触发时执行 Security 评审（加密、输入、文件、网络、依赖、认证），Code 评审与 QA 按分配执行；底线——执行者 → 每项任务的 goal 评审 → 史诗终审验收——永不打折，未分配的阶段永不运行。三个命名轨道：

| 轨道 | 路径 | 适用 |
|---|---|---|
| full | 完整流水线（默认）；每项任务按分配的流程执行 | 涉及契约、架构、多模块的变更 |
| fast-track | 需求访谈 → 执行者 → Code 评审（风险触发时加 Security）→ 提交 | 小而可回退的修改：1–2 个文件、无新契约、无架构决策 |
| analysis | 分析轨道 | 不改代码的专家判断 |

fast-track 中永不裁剪的保证：简报、执行者的 Phase 0、至少一次完整评审、仅在批准后提交。当请求满足小型化标准时由需求访谈提出该轨道；决定权始终在用户。执行者或评审者一旦嗅到架构级规模即升级，任务携带着已完成的简报转入完整流水线。

## 分析轨道

适用于需要专家判断但无需改码的请求：全项目审计、功能可行性评估、风险排查。该轨道与开发流水线**并行**，绝不修改代码：

```
/analyze "全面审计整个项目"
        │
        ▼
需求访谈（track: analysis；成功标准 = 报告必须回答的问题；
         焦点：安全 | 架构 | 质量 | 全部 | 功能可行性）
        │
        ▼   按焦点并行专家审计：
   architect ── security-review ── code-review ── tech-lead（功能可行性）
        │
        ▼
analyst — 综合：按实际代码复核专家断言，依证据裁决矛盾，
        按 severity × effort 排定优先级
        │
        ▼
.ai/analysis/{epic}-{date}/REPORT.md + 写入知识库（.ai/docs）
        │
        ▼
桥接："发现 N 和 M 已可作为史诗——要启动流水线吗？"
```

- 报告中的每条断言要么经代码验证（`[verified]`），要么如实标注 `[hypothesis]` 并附验证方法。
- 报告会登记到项目知识库，下一个开发史诗可通过 wiki 索引读到它。
- 本轨道不包含 QA / 史诗验收 / 评审循环——它不改变任何东西；只有接受桥接后才开始开发。

## 安装

**插件市场（主渠道）：**
1. ZCode → Plugin Marketplace → **Add → Add Plugin Marketplace** → 粘贴本仓库 URL。
2. **Personal → ZCode Pipeline → Install** → 重启会话。
3. 验证：15 个智能体、`/init-project` 命令、`pipeline` 技能。


## 使用

```
/init-project                                # 每个项目一次
"跑一下流水线：增加密码短语模式"               # 任意功能/修复/重构
/analyze "全面审计整个项目"                    # 专家分析，不改代码
/git-commit "fix: ..."                        # 安全提交已暂存的改动
```

之后只需回答交互式提问——阶段顺序、评审、修复、状态与提交全部由流水线驱动。

## 仓库结构与贡献

```
marketplace.json            # 市场目录（仓库根 = 市场）
zcode-pipeline/             # 插件（目录名 == 清单名）
  .zcode-plugin/plugin.json
  agents/                   # 15 个子智能体
  commands/init-project.md
  skills/pipeline/SKILL.md  # 协调者规则
  assets/AGENTS-template.md # 带个性化占位符的全局规则模板
scripts/validate_prompts.py # 提示词 lint（必备章节、泄漏检查）
```

更新流程（提交与 CHANGELOG 使用英文）：
1. 只修改 `zcode-pipeline/{agents,commands,skills,assets}`。
2. 同步更新 `zcode-pipeline/.zcode-plugin/plugin.json` 与 `marketplace.json` 中的 `version`。
3. `python3 scripts/validate_prompts.py`（检测到个人数据泄漏或标记损坏时会直接失败——不要绕过）。
   自动强制：**GitHub Actions CI** 在每次 push/PR 时运行 lint；**pre-commit 钩子**（`scripts/hooks/pre-commit`）在本地阻止损坏的提交——安装一次：`git config core.hooksPath scripts/hooks`。
4. 提交 + CHANGELOG 记录；里程碑打 tag；`git push --follow-tags`。
5. 在 ZCode → Settings → Plugins 中更新插件。
6. 为标签创建 GitHub Release：`gh release create vX.Y.Z --title "vX.Y.Z — 标题" --notes "摘要"` — 没有描述的发布看起来不完整。

历史：[CHANGELOG.md](CHANGELOG.md)

## 许可证

Copyright © 2026 Mikhail Ilinsky。

本程序是自由软件：您可以根据自由软件基金会发布的 GNU 通用公共许可证（第 3 版或您选择的任何更高版本）的条款重新分发和/或修改它。

本程序的分发是出于希望它有用，但不提供任何保证；详见 [GNU 通用公共许可证](LICENSE)。
