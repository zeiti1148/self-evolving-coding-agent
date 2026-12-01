# Bug 修复经验的跨任务迁移：文献核验与评估协议

核验日期：2026-12-01。范围：第一手论文、作者项目页及官方代码；未复现论文实验。以下版本号是本报告实际阅读的版本，数字不能跨版本混用。

## 结论与证据边界

已有直接证据表明，固定基础模型、将历史修复过程转为可检索经验，可以提高后续软件问题的平均解决率。但这不意味着修好任意一个 bug 后，就能修好另一个相关 bug；收益取决于经验是否正确、适用条件是否相同、检索是否准确以及验证预算。最贴近本项目的证据来自 SWE-Exp、ExpeRepair 和 ReasoningBank，下表分别标明其边界。

必须区分三种现象：同一问题失败后携带反思重试；不同问题之间传递外部经验；更新模型参数后能力变化。本项目要验证第二种。开启新会话、换一个任务编号，仍不足以证明任务独立，还需排除相同补丁、代码克隆、重复 issue 和目标答案进入记忆。

## 第一手证据表

| 工作与已核验版本 | 经验机制与实验证据 | 能支持什么／不能支持什么 |
| --- | --- | --- |
| [Reflexion: Language Agents with Verbal Reinforcement Learning](https://proceedings.neurips.cc/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html)，NeurIPS 2023；[官方代码](https://github.com/noahshinn/reflexion) | 将反馈变成反思文本；官方策略明确读取“上次尝试”的轨迹或反思。 | 支持同任务重试；其编码结果不能直接作为 bug A → 新 bug B 的证据。 |
| [ExpeL: LLM Agents Are Experiential Learners](https://arxiv.org/html/2308.10144v2)，AAAI 2024、arXiv v2；[官方代码](https://github.com/LeapLabTHU/ExpeL) | 从训练任务成功／失败轨迹抽取洞见，并检索历史示例；另测 HotpotQA → FEVER 的知识迁移。 | 明确支持跨任务非参数学习；实验领域主要为问答、购物与交互环境，不是仓库级 bug 修复。跨分布实验还适配洞见，并非直接复制历史答案。 |
| [Voyager: An Open-Ended Embodied Agent with Large Language Models](https://voyager.minedojo.org/)，2023 项目论文；[官方代码](https://github.com/MineDojo/Voyager) | 将验证过的行为存为可执行技能，检索并组合；在新 Minecraft 世界完成新任务。 | 支持可复用技能库与迁移的设计；不能将游戏任务收益直接外推为修复收益。 |
| [SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering](https://arxiv.org/abs/2405.15793)，2024；[官方代码](https://github.com/SWE-agent/SWE-agent) | 围绕搜索、编辑、运行测试设计交互接口。 | 提供修复执行器与对照基线；原论文核心不是跨 issue 经验积累。题名应使用此正式版本，避免误引旧标题。 |
| [SWE-bench: Can Language Models Resolve Real-World GitHub Issues?](https://arxiv.org/abs/2310.06770)，ICLR 2024；[官方评估](https://www.swebench.com/SWE-bench/guides/evaluation/) | 根据真实 issue 和历史代码状态生成补丁，在隔离环境运行测试。 | 提供真实工程评估框架；单独跑出一个分数不证明经验迁移，也不等于补丁语义完全正确。 |
| [SWE-Exp: Experience-Driven Software Issue Resolution](https://arxiv.org/html/2507.23361v2)，v2，2026-02-02；[官方代码](https://github.com/cslsolow/SWE-Exp) | 从历史轨迹抽取问题理解与修改经验，向量召回后由 LLM 重排。Verified 上 DeepSeek-V3-0324 为 42.0%；直接使用历史问题与 gold patch 的消融为 36.0%。 | 直接支持经验抽象和选择对新 issue 有价值；不是仅学一个 bug 的实验，且执行结构、检索和计算成本均需控制。 |
| [ExpeRepair: Dual-Memory Enhanced LLM-based Repository-Level Program Repair](https://arxiv.org/html/2506.10484v1)，v1，2025-06-12；[官方代码](https://github.com/ExpeRepair/ExpeRepair) | 情景记忆保存具体示例，语义记忆保存策略，支持增删改；Lite 上完整系统 47.7%，去经验模块 41.3%。 | 直接支持修复经验复用；该版本未核实严格的按时间／仓库留出协议。官方运行流程先初始化、再对剩余问题使用记忆，不能直接当作严格前向迁移证明。 |
| [ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory](https://arxiv.org/html/2509.25140v2)，v2，2026-03-16；[官方代码](https://github.com/google-research/reasoning-bank) | 从空记忆开始顺序接收任务，依据自判成功和失败抽取策略。Verified 上 Gemini-2.5-flash 无记忆 34.2%、有记忆 38.8%。 | 直接支持任务流中的经验复用；MaTTS 额外扩大尝试预算，需与普通记忆收益分开。其他领域的跨网站实验不能替代跨仓库修复验证。 |
| [RE-TRAC: REcursive TRAjectory Compression for Deep Search Agents](https://arxiv.org/html/2602.02486v1)，v1，2026-02；[官方代码](https://github.com/microsoft/InfoAgent/blob/main/retrac/README.md) | 压缩已探索轨迹中的结论、证据和未探索方向，帮助后续 rollout。 | 主要是同一深度搜索问题的跨轨迹探索；“跨轨迹”不能等同于“跨 bug”。 |
| [MemGuard: Persisting Verifier Signals for LLM-Agent Memory Governance](https://arxiv.org/html/2608.21867v1)，v1，2026-08-22；[作者代码](https://github.com/whyyyyy123/MemGuard) | 将验证信号随经验保存，控制入库、检索和失效处理；区分运行可见反馈与隐藏评估结果。 | 为经验质量治理提供较新设计参考；属于预印本，本报告未独立复现其结果。 |

SWE-Exp 的 [v1](https://arxiv.org/html/2507.23361v1) 为 41.6%，v2 为 42.0%。v2 的无经验基线在不同小节出现 37.8%／37.2% 两种数值，仓库与时间排除条件也有歧义。因此不据此计算精确净收益。本次检查公开 [select_agent.py](https://github.com/cslsolow/SWE-Exp/blob/main/moatless/experience/exp_agent/select_agent.py) 时可见按仓库前缀排除，未在该文件见到日期过滤；这不排除上游已过滤，但“实现已严格按时间隔离”尚未得到验证。

## 可迁移到本项目的方法

建议存储“症状、根因、适用前提、失败路径、修复原则、验证证据、不适用条件、来源版本”，并把完整轨迹留作溯源。经验应指导诊断和验证，不能把源补丁当成目标修改命令。具体示例与抽象策略可分开索引，以便判断收益来自代码模仿还是原则迁移。

先尝试少量高相关经验，允许返回空结果；引入经验后仍需用目标代码和测试确认前提。SWE-Exp 报告经验过多及过度依赖会误导理解；ReasoningBank 也观察到更多检索经验未持续改善结果。因此还应保留失败经验和反例，记录“何时不能用”，并允许撤销错误经验。[SWE-Exp 讨论](https://arxiv.org/html/2507.23361v2#S6)、[ReasoningBank 消融](https://arxiv.org/html/2509.25140v2#A3.SS1)

## none／manual／system 公平评估协议

以下是建议协议，不代表本轮已经全部执行。三组必须共享目标任务、模型版本、工具权限、初始 checkout、随机种子集合和停止条件；每次启动独立会话与干净环境。

| 组别 | 输入 | 所回答的问题 |
| --- | --- | --- |
| none | 目标 issue、代码和允许的公开反馈，不提供历史经验 | 无经验基线有多强？ |
| manual | 从同一个冻结的既有经验库中预选一条，原样提供；选择者不可看目标答案 | 人工选择的既有经验能否帮助 Agent？ |
| system | 从该冻结库自动检索 top-1，原样提供，不重新抽取或改写 | 自动选择能否实现同样收益？ |

本轮源材料来自真实历史修复，通用版本经过助手审核与泛化。冻结源库包含 8 条记录，其中 4 条为通用经验；两个目标任务的合格候选合计涉及 3 条，实际选择涉及 2 条。manual 由助手在实验结果出现前预选，system 使用旧库的 `rank_references` 选取，二者均从同库选择一条并原样注入。选择者标记为 `assistant_proxy`，不能宣称真人专家对照，也不能把本轮称为完全自动提取实验。不得根据目标结果改写或重新选择 manual。

抽取质量属于第二阶段的独立消融：固定源轨迹、选择规则和预算，仅比较原始轨迹、自动抽象、人工审核抽象等表示。不要在主三组中同时改变经验内容与选择方式，否则无法分辨收益来自提取还是检索。

同预算要按在线总 token／成本计入检索、重排及读取经验，不能只限定动作次数。三组允许相同的调试和测试轮数；固定预算下提前完成可以停止。另报源任务求解、抽取和索引的离线成本，以及按目标任务数摊销后的总成本，避免把额外思考费用隐藏在“学习”阶段。

任务应预先分为三类：同机制但不同位置／实现的新 bug；跨仓库同机制 bug；表象相似但根因不同的反例。三类均跑上述三组；不要先看哪些目标能获益再筛选。主指标为最终独立测试通过率及回归率，辅以 token、耗时、首次有效定位和误用经验次数；报告配对收益与损失，不能只展示成功案例。

## 防泄漏与本轮实验边界

先冻结源数据、经验文件和检索索引，再揭示目标任务；记录哈希、时间与来源。源／目标按 issue、补丁、代码克隆族分组去重；跨仓库场景整仓留出。同仓真实历史学习可保留，但要独立报告，并确保源修复早于目标。隐藏测试和目标标准补丁只能由外部评估器使用，不可流入抽取器、检索器或下一轮经验。新任务应切回各自有缺陷的初始状态，避免源补丁直接改变目标代码。

公开 benchmark 还可能已进入基础模型训练；固定模型可减少组间混杂，却不能证明目标从未见过。可补充新采集任务或私有保留题；[SWE-rebench 官方论文](https://proceedings.neurips.cc/paper_files/paper/2025/hash/21bec6ace947b1b58967b945c8ac0f10-Abstract-Datasets_and_Benchmarks_Track.html) 提供持续收集较新工程任务的参考。

本轮已使用旧真实 checkout 的修复经验，完成两个全新自建、跨文件且相关的 bug 的真实修复实验；每个 bug 的 none、manual（`assistant_proxy`）、system（top-1）各重复三次，共 18 次运行，三组均为 6/6 成功，未观察到成功率提升或稳定的修复 token 节省。实际结果、预算、经验内容和逐项测试回执见[经验迁移实验前端说明](transfer-dashboard.md)及其公开快照。它是小样本受控实验，不是现实工程 benchmark；每组六次运行仍然只有两个独立目标 bug，不能据此声称普遍有效、统计显著或持续自我进化。后续分页缓存反例仅已准备，尚未运行模型，不计入这 18 次结果。
