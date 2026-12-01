# Workbench Layout Refinement

**Goal:** 解决用户反馈的拥挤排版与沉重侧边栏，保留已验证实验内容。

**Design:** 只有四个主要入口，采用顶部横向导航；正文居中，最大可读内容宽度约 1240px。浅色使用 #f6f8fa 画布、#ffffff 面板、#24313b 正文、#606f7b 次级文字和 #087e87 强调色；深色保持对应语义。使用系统中文字体，正文14–15px，次级说明不低于12px，主要章节间距32–40px。实验页用四个标签页和可展开次要指标区分阅读层级。

**References:** [Carbon header](https://v10.carbondesignsystem.com/components/UI-shell-header/usage/)、[Atlassian spacing](https://atlassian.design/foundations/spacing)、[Atlassian typography](https://atlassian.design/foundations/typography)、[NN/G progressive disclosure](https://www.nngroup.com/articles/progressive-disclosure/)。选择的是简化导航与逐层呈现原则，不复制其品牌样式。

**Implementation:** Vue 3现有组件，无新依赖。App.vue新壳使用独立类名，避开旧sidebar/mobile全局样式；共享styles.css仅调整基础色。实验组件负责tabs及其键盘操作，切页保留筛选状态。真实/模拟提示、跳转主内容、主题切换保持可用。

- [x] 替换侧边栏为顶部导航，调整留白、颜色和全局页宽。
- [x] 实验页四标签分区，次要指标折叠，增大正文与证据字号。
- [x] 验证键盘标签切换、筛选状态、下载与证据，不改实验数据。
- [x] 全量前端测试/构建，桌面、平板、手机和深色浏览器检查。
- [ ] 独立发布工作区同步相关增量，更新已授权GitHub分支并核验。
