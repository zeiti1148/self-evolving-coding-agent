# 经验迁移实验前端

在 Vue 工作台顶部选择「迁移实验」，或直接打开 `/#/experiments/transfer`。

```powershell
cd frontend
npm ci
npm run dev
```

默认地址为 `http://127.0.0.1:5173/#/experiments/transfer`。本页的真实实验快照随前端打包，查看、筛选、展开补丁和下载均不需要后端、API Key 或本地实验缓存；访问页面不会重新调用模型。

## 可以查看什么

页面按「结果概览」「经验来源」「运行记录」「方法与边界」分区。默认先呈现结论和三组主要指标，token 合计、轮数及耗时可展开「更多指标」查看。切换标签页会保留筛选和已展开的运行；标签页支持方向键、Home、End 操作。

- 无经验、助手预选、系统选择三组的通过率、修复 token、决策轮数和耗时，支持按任务切换。
- 两个新构造 bug 的初始失败测试与回归测试数量、实际选中的旧经验、排序分数及原文。
- 18 次运行的独立测试结果、378 条逐项测试回执、修改文件和实际补丁。
- 脱敏 JSON 下载、原报告和冻结经验库的 SHA256、相关论文链接，以及尚未执行的反例计划。

## 数据结论与边界

2026-12-01 批次于北京时间 2026-12-02 00:00:56 完成。两个独立构造任务 × 三种条件 × 每条件三次，共 18 次真实模型修复。每组均为 6/6 通过，修复 token 合计为无经验 207,259、助手预选 221,723、系统选择 218,221。经验提取消耗另计，共 248,615 token；修复阶段共 647,203 token。

本轮未观察到成功率提升，也未观察到稳定的用量下降；任务存在成功率上限。这不能证明经验无用，也不足以证明普遍迁移收益。manual 由助手代理预选，并非独立人类专家；固定 10 次决策上限并不等于相同 token 预算。测试合同对模型可见；这不是隐藏测试、生产事故或 SWE-bench 评测。反例项目仅完成准备，不计入已完成实验。

经验来自真实旧修复并经过助手通用化。冻结源库包含 8 条记录，其中 4 条为通用经验；本轮两个任务的合格候选合计涉及 3 条，实际选择涉及 2 条。页面只展示实际注入的经验原文，不把候选词项分解释成有效性证据。

## 公开证据与重新导出

可公开的快照为 [`frontend/src/data/transferExperiment.json`](../../frontend/src/data/transferExperiment.json)。聚合指标由逐次记录计算，数据下载与页面使用同一源文件。快照保留实验标识、指标、测试项、实际补丁、选中经验和哈希；不包含本机绝对路径、账户标识、API 配置、原始提示词或整个经验数据库。

[`scripts/export_transfer_dashboard.py`](../../scripts/export_transfer_dashboard.py) 从原始 `report.json`、预注册、冻结库和运行工作区生成快照。它验证实验完成状态、三组计划、哈希、经验注入、逐项测试和 token 回执，遇到缺失或矛盾证据会拒绝导出，不填充演示结果。

查看与构建页面是自包含的；**重新导出和重新执行实验不是**。它们需要留在本地的完整原始材料、初始 benchmark 源码及环境配置。本次公开提交不包含原始 ZIP、冻结数据库或全部运行工作区，SHA256 用于与持有原始材料者核对，不能替代对原始材料的独立审计。

```powershell
python scripts/export_transfer_dashboard.py <本地运行目录>/report.json --output frontend/src/data/transferExperiment.json
```

相关资料见[文献核验与评估协议](experience-transfer-2026-12-01-literature.md)。其中建议协议与本轮实际完成范围应分开阅读，以本页说明和真实快照为准。

## 验证

```powershell
cd frontend
npm test
npm run build
# 仓库根目录
python -m pytest backend/tests/test_transfer_dashboard_export.py
```

前端测试覆盖任务筛选、三组比较、候选选择、逐次证据展开、缺失用量和模拟/真实标识切换。导出器测试使用自包含证据夹具，不依赖私有实验缓存。

2026-12-02 验收：独立发布工作区的前端 210 项测试、导出器 19 项测试、TypeScript 检查与生产构建全部通过。真实浏览器验证了筛选、展开、下载、深浅主题、320/390 像素宽度和路由跳转；实验页无浏览器错误、无后端请求、无页面横向溢出。

## 排版调整的依据

根据使用反馈，将深色固定侧栏改为顶部导航，正文居中并扩大可用宽度；采用一致的模块间距和更大的正文，减少同屏次要信息。参考 [Carbon 顶部导航](https://v10.carbondesignsystem.com/components/UI-shell-header/usage/)、[Atlassian 间距](https://atlassian.design/foundations/spacing)与[文字层级](https://atlassian.design/foundations/typography)，以及 [NN/G 渐进披露](https://www.nngroup.com/articles/progressive-disclosure/)原则。实验数据和结论保持原样。

本次排版复验：212 项前端测试、TypeScript 检查和生产构建通过；四个分区在 1440/1024/768/390/320px 均无页面横向溢出。浏览器验证标签键盘操作、筛选状态保留、真实数据下载与主题切换，新建任务和经验记录的导航及手机显示也通过检查。原始快照 SHA256 保持不变。
