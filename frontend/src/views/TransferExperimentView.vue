<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { conditions, experiment, groupMetrics } from '../features/transferExperiment'
import snapshotUrl from '../data/transferExperiment.json?url'
import TransferRunDetails from '../components/TransferRunDetails.vue'

const scope = ref(''), runCase = ref(''), runCondition = ref(''), expandedRun = ref<string | null>(null)
const tabs = [
  { id: 'overview', label: '结果概览' },
  { id: 'references', label: '经验来源' },
  { id: 'runs', label: '运行记录', count: experiment.trials.length },
  { id: 'method', label: '方法与边界' },
] as const
const activeTab = ref<(typeof tabs)[number]['id']>('overview')
function onTabKeydown(event: KeyboardEvent, index: number) {
  const next = event.key === 'ArrowRight' ? (index + 1) % tabs.length
    : event.key === 'ArrowLeft' ? (index + tabs.length - 1) % tabs.length
    : event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : null
  if (next === null) return
  event.preventDefault()
  activeTab.value = tabs[next]!.id
  const tablist = (event.currentTarget as HTMLElement).closest('[role="tablist"]')
  tablist?.querySelectorAll<HTMLButtonElement>('[role="tab"]')[next]?.focus()
}
const referenceCase = ref(experiment.cases.find(item => item.label.includes('分页'))?.id ?? experiment.cases[0]!.id)
const referenceId = ref<string | null>(null)
const metrics = computed(() => groupMetrics(scope.value || undefined))
const maxMeanTokens = computed(() => Math.max(...metrics.value.map(group => group.meanRepairTokens ?? 0), 1))
const selectedCase = computed(() => experiment.cases.find(item => item.id === referenceCase.value)!)
const selectedReference = computed(() => selectedCase.value.references.find(item => item.id === (referenceId.value ?? selectedCase.value.manualReferenceId)))
const filteredRuns = computed(() => experiment.trials.filter(run => (!runCase.value || run.caseId === runCase.value) && (!runCondition.value || run.condition === runCondition.value)))
const pairedCount = computed(() => metrics.value.find(group => group.condition === 'none')?.runs ?? 0)
function completeTotal(values: (number | null)[]) { return values.length && values.every(value => value !== null && Number.isFinite(value)) ? values.reduce<number>((total, value) => total + value!, 0) : null }
const totalRepairTokens = computed(() => completeTotal(experiment.trials.map(run => run.repairTokens)))
const totalExtractionTokens = computed(() => completeTotal(experiment.trials.map(run => run.extractionTokens)))
const totalTokens = computed(() => completeTotal([totalRepairTokens.value, totalExtractionTokens.value]))
const completedAt = new Intl.DateTimeFormat('zh-CN', { timeZone: 'Asia/Shanghai', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(experiment.study.finishedAt))
const number = (value: number | null | undefined, decimals = 0) => value == null ? '未记录' : value.toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
const conditionLabel = (condition: string) => conditions.find(item => item.id === condition)?.label ?? condition
const caseLabels: Record<string, string> = { 'python-config-overlay': '配置覆盖', 'python-page-window': '分页窗口' }
const caseLabel = (caseId: string) => caseLabels[caseId] ?? experiment.cases.find(item => item.id === caseId)?.label ?? caseId
function delta(value: number | null | undefined) { return value == null ? '未记录' : `${value < 0 ? '−' : '+'}${Math.abs(value).toFixed(1)}%` }
function toggleRun(id: string) { expandedRun.value = expandedRun.value === id ? null : id }
watch([runCase, runCondition], () => { expandedRun.value = null })
watch(referenceCase, () => { referenceId.value = null })
</script>

<template>
  <div class="transfer-page">
    <header class="transfer-heading">
      <div><h1>经验迁移实验</h1><p>旧 bug 的修复经验，能帮助 Agent 修好相关的新 bug 吗？</p></div>
      <a class="button secondary transfer-download" :href="snapshotUrl" download="experience-transfer-2026-12-01.json" data-testid="transfer-download">下载脱敏数据 <span aria-hidden="true">↓</span></a>
    </header>

    <div class="transfer-tabs" role="tablist" aria-label="实验结果章节">
      <button v-for="(tab, index) in tabs" :id="`transfer-tab-${tab.id}`" :key="tab.id" type="button" role="tab" :aria-selected="activeTab === tab.id" :aria-controls="`transfer-panel-${tab.id}`" :tabindex="activeTab === tab.id ? 0 : -1" @click="activeTab = tab.id" @keydown="onTabKeydown($event, index)">{{ tab.label }}<span v-if="'count' in tab" class="transfer-tab-count">{{ tab.count }}</span></button>
    </div>

    <div id="transfer-panel-overview" v-show="activeTab === 'overview'" class="transfer-tab-panel" role="tabpanel" aria-labelledby="transfer-tab-overview" tabindex="0">
    <section class="transfer-verdict" aria-labelledby="transfer-conclusion">
      <div class="transfer-verdict-main">
        <span class="transfer-snapshot">已完成的真实实验 · 2026-12-01 批次</span>
        <h2 id="transfer-conclusion">本轮未观察到修复成功率提升</h2>
        <p>三组均成功修复全部任务，加入经验后的修复 token 也未稳定减少。当前任务出现成功率上限，不能据此认定经验无用。</p>
      </div>
      <dl class="transfer-protocol-facts">
        <div><dt>完整实验</dt><dd>18 <span>次运行</span></dd></div>
        <div><dt>独立任务</dt><dd>2 <span>个 bug</span></dd></div>
        <div><dt>每组重复</dt><dd>3 <span>次 / 任务</span></dd></div>
      </dl>
    </section>

    <section class="transfer-comparison" aria-labelledby="transfer-comparison-title" data-testid="transfer-comparison">
      <div class="transfer-section-heading">
        <div><h2 id="transfer-comparison-title">同一任务，三种经验条件</h2><p>固定初始代码、模型与决策预算，比较修复结果和用量。</p></div>
        <div class="transfer-scope" role="group" aria-label="比较任务范围">
          <button type="button" :aria-pressed="scope === ''" @click="scope = ''">全部任务</button>
          <button v-for="item in experiment.cases" :key="item.id" type="button" :aria-pressed="scope === item.id" @click="scope = item.id">{{ caseLabel(item.id) }}</button>
        </div>
      </div>
      <div class="transfer-groups" aria-live="polite">
        <article v-for="group in metrics" :key="group.condition" class="transfer-group" :class="`transfer-condition-${group.condition}`" data-testid="transfer-group">
          <div class="transfer-group-name"><span class="transfer-condition-dot" aria-hidden="true"></span><h3>{{ conditionLabel(group.condition) }}</h3><span v-if="group.condition === 'none'" class="transfer-baseline-label">基线</span></div>
          <p class="transfer-group-description">{{ group.condition === 'none' ? '不给历史经验' : group.condition === 'manual' ? '助手按合同提前预选一条' : '从同一冻结库自动排序选一条' }}</p>
          <div class="transfer-rate"><strong data-testid="success-denominator">{{ group.passed }} / {{ group.runs }}</strong><span>成功修复</span><b>{{ group.runs ? number(group.passed / group.runs * 100) : '—' }}%</b></div>
          <dl class="transfer-cost">
            <div><dt>平均修复 token</dt><dd>{{ number(group.meanRepairTokens, 1) }}</dd></div>
            <div class="transfer-token-track" aria-hidden="true"><span :style="{ width: `${(group.meanRepairTokens ?? 0) / maxMeanTokens * 100}%` }"></span></div>
            <div class="transfer-delta"><dt>相对无经验</dt><dd :class="group.condition === 'none' ? '' : (group.repairDeltaPercent ?? 0) >= 0 ? 'transfer-cost-up' : 'transfer-cost-down'">{{ group.condition === 'none' ? '比较基线' : delta(group.repairDeltaPercent) }}</dd></div>
          </dl>
        </article>
      </div>
      <details class="transfer-more-metrics">
        <summary>更多指标<span>token 合计、决策轮数与耗时</span></summary>
        <div class="transfer-extra-table-wrap"><table class="transfer-extra-table"><caption class="transfer-sr-only">当前任务范围的补充指标</caption><thead><tr><th scope="col">经验条件</th><th scope="col">修复 token 合计</th><th scope="col">平均提取 token</th><th scope="col">平均决策轮数</th><th scope="col">平均总耗时</th></tr></thead><tbody><tr v-for="group in metrics" :key="group.condition"><th scope="row">{{ conditionLabel(group.condition) }}</th><td data-label="修复 token 合计">{{ number(group.repairTokensTotal) }}</td><td data-label="平均提取 token">{{ number(group.meanExtractionTokens, 1) }}</td><td data-label="平均决策轮数">{{ number(group.meanDecisions, 1) }} 轮</td><td data-label="平均总耗时">{{ number(group.meanSeconds, 1) }} 秒</td></tr></tbody></table></div>
      </details>
      <div class="transfer-comparison-note"><strong>每个经验组分别：0 对获益，0 对受损，{{ pairedCount }} 对持平。</strong><p>助手预选、系统选择分别与同任务、同重复轮次的无经验组配对。成功要求目标和回归测试全部通过、数量一致且无跳过；分母保留全部运行。</p></div>
      <p class="transfer-accounting">修复 token 不含修复后的经验提取；总耗时包含提取及独立终验。预选组的 manual 标签指助手代理，<strong>不是独立人类专家实验</strong>。</p>
    </section>

    <section class="transfer-study-design" aria-labelledby="transfer-design-title">
      <div class="transfer-section-heading"><div><h2 id="transfer-design-title">先固定问题，再看结果</h2><p>两个任务都是新构造的受控小项目；原始缺陷和公开测试合同在运行前冻结。</p></div></div>
      <div class="transfer-task-pair">
        <article v-for="item in experiment.cases" :key="item.id"><h3>{{ item.label }}</h3><p>{{ item.description }}</p><div><span class="transfer-original-failure">原始目标失败 <b>{{ item.baseline.targetFailed }}</b></span><span>原始回归通过 <b>{{ item.baseline.regressionPassed }}</b></span></div></article>
      </div>
      <p class="transfer-accounting">模型能查看这些固定合同测试，<strong>不是隐藏测试集</strong>。这 18 次运行只覆盖 <strong>2 个独立 bug</strong>，不是 18 个独立缺陷，也不是生产事故或 SWE-bench 基准。后续 {{ experiment.followup.plannedTrials }} 次缓存反例<strong>已准备，未运行</strong>，不计入本轮结果。</p>
    </section>
    </div>

    <div id="transfer-panel-references" v-show="activeTab === 'references'" class="transfer-tab-panel" role="tabpanel" aria-labelledby="transfer-tab-references" tabindex="0">
    <section class="transfer-references" aria-labelledby="transfer-reference-title">
      <div class="transfer-section-heading"><div><h2 id="transfer-reference-title">经验是怎么选中、怎么提供的</h2><p>开始修复前固定一条原文，此后每次决策发送同一条参考。</p></div></div>
      <div class="transfer-reference-body">
        <div class="transfer-reference-sidebar">
          <div class="transfer-reference-tabs" role="group" aria-label="查看任务经验来源"><button v-for="item in experiment.cases" :key="item.id" type="button" :aria-pressed="referenceCase === item.id" :aria-label="`查看${caseLabel(item.id)}来源`" @click="referenceCase = item.id">{{ caseLabel(item.id) }}</button></div>
          <p class="transfer-selection-explanation">{{ selectedCase.manualReferenceId === selectedCase.systemReferenceId ? '助手与系统选中了同一条整数经验，不能用这个任务比较两种选择的质量。' : '助手预选集合下标经验，系统选中整数经验。排序有差异，但本轮没有观察到修复质量差异。' }}</p>
          <div class="transfer-candidate-list" aria-label="合格经验候选">
            <button v-for="candidate in selectedCase.candidates" :key="candidate.id" type="button" class="transfer-candidate" :disabled="!selectedCase.references.some(reference => reference.id === candidate.id)" :aria-pressed="selectedReference?.id === candidate.id" @click="referenceId = candidate.id">
              <span class="transfer-candidate-top"><strong>{{ candidate.title }}</strong><span>词项分 {{ candidate.score }}</span></span>
              <span class="transfer-candidate-tags"><span v-if="candidate.id === selectedCase.manualReferenceId">助手预选</span><span v-if="candidate.id === selectedCase.systemReferenceId">系统选择</span><span v-if="candidate.id !== selectedCase.manualReferenceId && candidate.id !== selectedCase.systemReferenceId">未选中，未提供原文</span></span>
            </button>
          </div>
          <p class="transfer-accounting">两条候选均匹配 AssertionError。词项分来自当时的排序规则，不是人工相关性评分，也不是有效性证明。</p>
        </div>
        <article v-if="selectedReference" class="transfer-reference-text" aria-live="polite">
          <div class="transfer-reference-title"><span>实际提供的经验原文</span><h3>{{ selectedReference.title }}</h3></div>
          <dl><div><dt>根因</dt><dd>{{ selectedReference.rootCause }}</dd></div><div><dt>修复原则</dt><dd>{{ selectedReference.solution }}</dd></div><div><dt>适用条件</dt><dd><ul><li v-for="(item, index) in selectedReference.applicability" :key="index">{{ item }}</li></ul></dd></div><div v-if="selectedReference.constraints.length"><dt>约束与边界</dt><dd><ul><li v-for="(item, index) in selectedReference.constraints" :key="index">{{ item }}</li></ul></dd></div></dl>
          <details class="transfer-provenance"><summary>查看经验 ID 与内容哈希</summary><p><span>经验 ID</span><code>{{ selectedReference.id }}</code></p><p><span>SHA256</span><code>{{ selectedReference.sha256 }}</code></p></details>
        </article>
      </div>
      <p class="transfer-reference-footnote">来源是 2026-11-14 冻结的真实 checkout 修复记录；通用版本经过助手审阅与泛化，不能称为完全自动抽取。记录能证明提供了什么、修改了什么，不能证明模型的内部推理或经验的因果收益。</p>
    </section>
    </div>

    <div id="transfer-panel-runs" v-show="activeTab === 'runs'" class="transfer-tab-panel" role="tabpanel" aria-labelledby="transfer-tab-runs" tabindex="0">
    <section class="transfer-ledger" aria-labelledby="transfer-runs-title">
      <div class="transfer-section-heading"><div><h2 id="transfer-runs-title">18 次真实运行</h2><p>按任务和条件筛选；展开一次运行，核对逐项测试和实际补丁。</p></div><span class="transfer-result-count" role="status">显示 {{ filteredRuns.length }} / {{ experiment.trials.length }} 次</span></div>
      <div class="transfer-run-filters"><label for="transfer-run-case">任务<select id="transfer-run-case" v-model="runCase"><option value="">全部任务</option><option v-for="item in experiment.cases" :key="item.id" :value="item.id">{{ caseLabel(item.id) }}</option></select></label><label for="transfer-run-condition">经验条件<select id="transfer-run-condition" v-model="runCondition"><option value="">全部条件</option><option v-for="condition in conditions" :key="condition.id" :value="condition.id">{{ condition.label }}</option></select></label><p>筛选仅影响运行列表，不改变上方比较口径。</p></div>
      <div class="transfer-run-table-wrap">
        <table class="transfer-run-table"><caption class="transfer-sr-only">已完成的经验迁移实验运行记录</caption><thead><tr><th scope="col">任务 / 重复</th><th scope="col">经验条件</th><th scope="col">结果</th><th scope="col">修复 token</th><th scope="col">决策轮数</th><th scope="col">总耗时</th><th scope="col">证据</th></tr></thead><tbody>
          <template v-for="run in filteredRuns" :key="run.id">
            <tr data-testid="transfer-run-row" :class="{ 'transfer-expanded-row': expandedRun === run.id }"><th scope="row"><span>{{ caseLabel(run.caseId) }}</span><small>第 {{ run.repetition }} 次</small></th><td data-label="经验条件">{{ conditionLabel(run.condition) }}</td><td data-label="结果"><span :class="run.outcome === 'passed' ? 'transfer-run-success' : 'transfer-run-failure'">{{ run.outcome === 'passed' ? '通过' : '未通过' }}</span></td><td data-label="修复 token">{{ number(run.repairTokens) }}</td><td data-label="决策轮数">{{ number(run.decisions) }}</td><td data-label="总耗时">{{ number(run.elapsedMs == null ? null : run.elapsedMs / 1000, 1) }} 秒</td><td class="transfer-run-action"><button type="button" :aria-expanded="expandedRun === run.id" :aria-controls="`transfer-detail-${run.id}`" :aria-label="`${expandedRun === run.id ? '收起' : '展开'}${caseLabel(run.caseId)}${conditionLabel(run.condition)}第${run.repetition}次运行证据`" @click="toggleRun(run.id)">{{ expandedRun === run.id ? '收起' : '查看证据' }} <span aria-hidden="true">{{ expandedRun === run.id ? '−' : '+' }}</span></button></td></tr>
            <tr v-if="expandedRun === run.id" class="transfer-detail-row"><td colspan="7"><TransferRunDetails :id="`transfer-detail-${run.id}`" :run="run" /></td></tr>
          </template>
        </tbody></table>
      </div>
      <p class="transfer-ledger-footnote">本页读取已完成的脱敏快照，不发起模型请求。完成时间：{{ completedAt }}（北京时间）。完整用量包含修复 {{ number(totalRepairTokens) }} token 和经验提取 {{ number(totalExtractionTokens) }} token；本批记录 112 次模型请求，合计 {{ number(totalTokens) }} token。</p>
    </section>
    </div>

    <div id="transfer-panel-method" v-show="activeTab === 'method'" class="transfer-tab-panel" role="tabpanel" aria-labelledby="transfer-tab-method" tabindex="0">
    <div class="transfer-context-grid">
      <section class="transfer-context" aria-labelledby="transfer-budget-title"><h2 id="transfer-budget-title">预算与证据边界</h2><dl><div><dt>模型</dt><dd>{{ experiment.study.model }}</dd></div><div><dt>每次决策上限</dt><dd>{{ experiment.study.maxDecisions }} 轮</dd></div><div><dt>隔离策略</dt><dd>每次独立工作区和输出库；新经验不反馈冻结来源库。</dd></div><div><dt>用量口径</dt><dd>相同步数不等于相同 token 或费用；不含离线训练、通用化及单独连通性检查。</dd></div></dl><details class="transfer-provenance"><summary>查看实验快照校验值</summary><p><span>批次</span><code>{{ experiment.study.id }}</code></p><p><span>原始报告 SHA256</span><code>{{ experiment.study.reportSha256 }}</code></p><p><span>冻结经验 SHA256</span><code>{{ experiment.study.referenceSha256 }}</code></p><p><span>预登记 SHA256</span><code>{{ experiment.study.preregistrationSha256 }}</code></p></details></section>
      <section class="transfer-context transfer-followup" aria-labelledby="transfer-followup-title"><span class="transfer-prepared">已准备，未运行</span><h2 id="transfer-followup-title">下一项：分页缓存反例</h2><p>分页算术本身正确，缺陷在跨请求缓存隔离与返回对象共享；回归要求保留缓存复用。</p><div class="transfer-followup-baseline"><span><b>{{ experiment.followup.targetFailed }}</b> 原始目标失败</span><span><b>{{ experiment.followup.regressionPassed }}</b> 原始回归通过</span></div><p>三组各三次，共 {{ experiment.followup.plannedTrials }} 次待执行计划。尚未调用外部模型，<strong>不计入本轮 18 次实测结果</strong>。</p></section>
    </div>

    <section class="transfer-limitations" aria-labelledby="transfer-limitations-title"><h2 id="transfer-limitations-title">这份结果能说明什么</h2><ul><li v-for="(limitation, index) in experiment.limitations" :key="index">{{ limitation }}</li></ul><h3>报告与相关研究</h3><div class="transfer-source-links"><a v-for="source in experiment.sources" :key="source.url" :href="source.url" target="_blank" rel="noopener noreferrer">{{ source.title }}<span class="transfer-sr-only">（新窗口打开）</span></a></div><p>文献支持有条件的跨任务迁移，但模型、任务与执行预算不同，论文收益不能直接当作本项目的结果。</p></section>
    </div>
  </div>
</template>

<style scoped>
.transfer-page { display: grid; gap: 32px; min-width: 0; font-size: 14px; line-height: 1.75; }
.transfer-heading { display: flex; justify-content: space-between; align-items: center; gap: 24px; }
.transfer-heading h1 { font-size: 30px; line-height: 1.4; letter-spacing: -.5px; }
.transfer-heading p { color: var(--muted); margin-top: 8px; font-size: 14px; }
.transfer-download { flex-shrink: 0; font-size: 14px; }
.transfer-download > span { font-size: 18px; }
.transfer-tabs { display: flex; gap: 8px; border-bottom: 1px solid var(--line); min-width: 0; overflow-x: auto; scrollbar-width: thin; }
.transfer-tabs > button { position: relative; display: flex; align-items: center; gap: 8px; flex: 0 0 auto; min-height: 52px; padding: 12px 22px; border-bottom: 3px solid transparent; background: transparent; color: var(--muted); font-size: 14px; white-space: nowrap; }
.transfer-tabs > button:first-child { padding-left: 0; padding-right: 26px; }
.transfer-tabs > button[aria-selected=true] { color: var(--ink); border-bottom-color: var(--accent); font-weight: 600; }
.transfer-tabs > button:hover { color: var(--ink); }
.transfer-tabs > button:focus-visible { outline-offset: -4px; }
.transfer-tab-count { color: var(--muted); font-size: 12px; font-weight: 400; }
.transfer-tab-panel { display: grid; gap: 40px; min-width: 0; }
.transfer-comparison,.transfer-references,.transfer-ledger { min-width: 0; padding: 32px; background: var(--surface); border: 1px solid var(--line); border-radius: 12px; }
.transfer-verdict { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 48px; align-items: center; padding: 4px 0 32px; border-bottom: 1px solid var(--line); }
.transfer-snapshot { color: var(--muted); font-size: 12px; }
.transfer-verdict h2 { font-size: 24px; line-height: 1.5; margin: 12px 0; letter-spacing: -.3px; }
.transfer-verdict p { max-width: 62ch; font-size: 14px; color: var(--muted); line-height: 1.9; }
.transfer-protocol-facts { display: grid; grid-template-columns: repeat(3, auto); gap: 28px; margin: 0; }
.transfer-protocol-facts dt { color: var(--muted); font-size: 12px; margin-bottom: 12px; }
.transfer-protocol-facts dd { margin: 0; font-size: 28px; font-weight: 600; line-height: 1.5; font-variant-numeric: tabular-nums; white-space: nowrap; }
.transfer-protocol-facts dd span { display: block; font-size: 12px; font-weight: 400; color: var(--muted); margin-top: 4px; }
.transfer-section-heading { display: flex; justify-content: space-between; align-items: center; gap: 24px; margin-bottom: 28px; }
.transfer-section-heading h2,.transfer-context h2,.transfer-limitations h2 { font-size: 20px; line-height: 1.5; }
.transfer-section-heading p { margin-top: 8px; font-size: 14px; color: var(--muted); }
.transfer-scope,.transfer-reference-tabs { display: inline-flex; flex-wrap: wrap; gap: 4px; padding: 4px; background: var(--surface-soft); border-radius: 7px; }
.transfer-scope button,.transfer-reference-tabs button { background: transparent; color: var(--muted); padding: 8px 14px; min-height: 40px; border-radius: 5px; font-size: 13px; white-space: nowrap; }
.transfer-scope button[aria-pressed=true],.transfer-reference-tabs button[aria-pressed=true] { background: var(--surface); color: var(--accent); font-weight: 600; box-shadow: 0 1px 3px var(--line); }
.transfer-scope button:hover,.transfer-reference-tabs button:hover { color: var(--accent); }
.transfer-groups { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); }
.transfer-group { min-width: 0; padding: 0 32px; --group-color: var(--muted); }
.transfer-group:first-child { padding-left: 0; }
.transfer-group:last-child { padding-right: 0; }
.transfer-group.transfer-condition-manual { --group-color: var(--accent); }
.transfer-group + .transfer-group { border-left: 1px solid var(--line); }
.transfer-group-name { display: flex; align-items: center; gap: 10px; }
.transfer-group-name h3 { font-size: 16px; }
.transfer-condition-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--group-color); }
.transfer-baseline-label { font-size: 12px; color: var(--muted); margin-left: auto; }
.transfer-group-description { font-size: 12px; line-height: 1.7; color: var(--muted); min-height: 42px; margin-top: 8px; }
.transfer-rate { display: flex; align-items: baseline; gap: 12px; margin: 16px 0 24px; font-variant-numeric: tabular-nums; }
.transfer-rate strong { font-size: 34px; line-height: 1.4; letter-spacing: -.6px; white-space: nowrap; }
.transfer-rate span { font-size: 12px; color: var(--muted); }
.transfer-rate b { margin-left: auto; font-size: 13px; font-weight: 400; color: var(--muted); }
.transfer-cost { margin: 0; font-size: 13px; }
.transfer-cost > div:not(.transfer-token-track) { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; }
.transfer-cost dt { color: var(--muted); }
.transfer-cost dd { margin: 0; font-variant-numeric: tabular-nums; }
.transfer-cost > div:first-child { display: block; }
.transfer-cost > div:first-child dd { font-size: 24px; font-weight: 600; margin-top: 8px; }
.transfer-token-track { height: 6px; border-radius: 3px; overflow: hidden; background: var(--surface-soft); margin: 12px 0 14px; }
.transfer-token-track span { display: block; height: 100%; background: var(--group-color); border-radius: inherit; }
.transfer-cost-up { color: var(--warning); font-weight: 600; }
.transfer-cost-down { color: var(--success); font-weight: 600; }
.transfer-more-metrics { margin-top: 28px; border-block: 1px solid var(--line); }
.transfer-more-metrics summary { display: flex; align-items: baseline; flex-wrap: wrap; gap: 10px; padding: 16px 0; color: var(--accent); font-size: 14px; }
.transfer-more-metrics summary::before { content: '+'; width: 12px; }
.transfer-more-metrics[open] summary::before { content: '−'; }
.transfer-more-metrics summary > span { color: var(--muted); font-size: 12px; }
.transfer-extra-table-wrap { padding-bottom: 20px; }
.transfer-extra-table { width: 100%; border-collapse: collapse; text-align: left; font-size: 13px; }
.transfer-extra-table th,.transfer-extra-table td { padding: 12px 16px; border-bottom: 1px solid var(--line); font-variant-numeric: tabular-nums; }
.transfer-extra-table thead th { color: var(--muted); font-size: 12px; font-weight: 400; }
.transfer-extra-table th:first-child { padding-left: 0; }
.transfer-extra-table tbody th { font-weight: 500; }
.transfer-extra-table tr:last-child td,.transfer-extra-table tr:last-child th { border-bottom: 0; }
.transfer-comparison-note { font-size: 13px; margin-top: 24px; line-height: 1.9; }
.transfer-comparison-note strong { font-weight: 500; }
.transfer-comparison-note p { margin-top: 8px; color: var(--muted); max-width: 100ch; }
.transfer-accounting { font-size: 12px; line-height: 1.9; color: var(--muted); }
.transfer-comparison > .transfer-accounting { margin-top: 12px; }
.transfer-accounting strong { font-weight: 500; color: var(--ink); }
.transfer-task-pair { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 40px; }
.transfer-task-pair h3 { font-size: 16px; line-height: 1.7; }
.transfer-task-pair p { font-size: 14px; color: var(--muted); line-height: 1.9; margin: 12px 0 16px; }
.transfer-task-pair article > div { display: flex; flex-wrap: wrap; gap: 20px; color: var(--muted); font-size: 13px; }
.transfer-task-pair b { font-size: 15px; color: var(--ink); margin-left: 8px; }
.transfer-task-pair .transfer-original-failure,.transfer-task-pair .transfer-original-failure b { color: var(--warning); }
.transfer-study-design > .transfer-accounting { margin-top: 24px; padding-top: 20px; border-top: 1px solid var(--line); }
.transfer-reference-body { display: grid; grid-template-columns: minmax(250px,.85fr) minmax(0,1.4fr); gap: 40px; align-items: start; }
.transfer-reference-sidebar { min-width: 0; }
.transfer-reference-tabs { display: flex; }
.transfer-reference-tabs button { flex: 1; }
.transfer-selection-explanation { margin: 24px 0; font-size: 14px; line-height: 1.9; }
.transfer-candidate-list { display: grid; gap: 12px; margin: 24px 0; }
.transfer-candidate { width: 100%; text-align: left; padding: 18px; border: 1px solid var(--line); border-radius: 7px; background: transparent; color: var(--ink); }
.transfer-candidate[aria-pressed=true] { border-color: var(--accent); }
.transfer-candidate:disabled { opacity: 1; cursor: default; }
.transfer-candidate-top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 8px 16px; }
.transfer-candidate-top strong { font-size: 14px; font-weight: 500; overflow-wrap: anywhere; }
.transfer-candidate-top > span { font-size: 12px; color: var(--muted); white-space: nowrap; }
.transfer-candidate-tags { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; }
.transfer-candidate-tags span { font-size: 12px; color: var(--muted); }
.transfer-reference-text { min-width: 0; padding: 28px 32px; background: var(--surface-soft); border-radius: 8px; }
.transfer-reference-title > span { font-size: 12px; color: var(--muted); }
.transfer-reference-title h3 { font-size: 18px; line-height: 1.7; margin-top: 10px; }
.transfer-reference-text dl { display: grid; gap: 24px; margin: 24px 0; }
.transfer-reference-text dt { color: var(--muted); font-size: 12px; margin-bottom: 8px; }
.transfer-reference-text dd { margin: 0; font-size: 14px; line-height: 1.9; white-space: pre-wrap; overflow-wrap: anywhere; }
.transfer-reference-text ul { margin: 0; padding-left: 19px; }
.transfer-provenance { font-size: 12px; line-height: 1.9; }
.transfer-provenance summary { color: var(--accent); padding: 10px 0; }
.transfer-provenance summary::before { content: '+'; display: inline-block; width: 19px; }
.transfer-provenance[open] summary::before { content: '−'; }
.transfer-provenance p { margin: 12px 0; }
.transfer-provenance p > span { display: block; color: var(--muted); }
.transfer-provenance code { display: block; overflow-wrap: anywhere; }
.transfer-reference-footnote { padding-top: 24px; margin-top: 32px; border-top: 1px solid var(--line); color: var(--muted); font-size: 12px; line-height: 1.9; }
.transfer-result-count { font-size: 13px; color: var(--muted); white-space: nowrap; }
.transfer-run-filters { display: flex; flex-wrap: wrap; gap: 20px; align-items: flex-end; margin-bottom: 28px; }
.transfer-run-filters label { width: 190px; margin: 0; color: var(--muted); font-size: 13px; font-weight: 400; }
.transfer-run-filters select { font-size: 14px; margin-top: 8px; padding: 10px 12px; min-height: 44px; }
.transfer-run-filters p { color: var(--muted); font-size: 12px; margin-bottom: 12px; }
.transfer-run-table-wrap { min-width: 0; }
.transfer-run-table { width: 100%; border-collapse: collapse; text-align: left; font-size: 14px; }
.transfer-run-table th,.transfer-run-table td { padding: 16px; border-bottom: 1px solid var(--line); }
.transfer-run-table th:first-child { padding-left: 0; }
.transfer-run-table td:last-child { padding-right: 0; }
.transfer-run-table thead th { color: var(--muted); font-weight: 400; font-size: 12px; white-space: nowrap; }
.transfer-run-table tbody th { font-weight: 500; }
.transfer-run-table small { display: block; font-size: 12px; color: var(--muted); margin-top: 4px; }
.transfer-run-table td { font-variant-numeric: tabular-nums; }
.transfer-run-success { color: var(--success); font-size: 13px; }
.transfer-run-failure { color: var(--danger); font-size: 13px; }
.transfer-run-action button { background: transparent; color: var(--accent); padding: 8px 0; min-height: 40px; font-size: 13px; white-space: nowrap; }
.transfer-run-action button > span { padding-left: 8px; }
.transfer-expanded-row { background: var(--surface-soft); }
.transfer-run-table .transfer-detail-row > td { padding: 0; }
.transfer-ledger-footnote { color: var(--muted); font-size: 12px; line-height: 1.9; margin-top: 24px; }
.transfer-context-grid { display: grid; grid-template-columns: repeat(2,minmax(0,1fr)); gap: 48px; }
.transfer-context { min-width: 0; }
.transfer-context dl { display: grid; gap: 20px; margin: 28px 0 24px; font-size: 14px; }
.transfer-context dl > div { display: grid; grid-template-columns: 110px minmax(0,1fr); gap: 16px; }
.transfer-context dt { color: var(--muted); }
.transfer-context dd { margin: 0; overflow-wrap: anywhere; }
.transfer-followup { padding-left: 40px; border-left: 1px solid var(--line); }
.transfer-prepared { display: inline-block; color: var(--warning); font-size: 12px; margin-bottom: 12px; }
.transfer-followup > p { margin-top: 20px; color: var(--muted); font-size: 14px; line-height: 1.9; }
.transfer-followup-baseline { display: flex; flex-wrap: wrap; gap: 28px; margin: 24px 0; color: var(--muted); font-size: 13px; }
.transfer-followup-baseline b { font-size: 26px; color: var(--ink); margin-right: 8px; }
.transfer-limitations { border-top: 1px solid var(--line); padding-top: 32px; }
.transfer-limitations ul { display: grid; gap: 12px; padding-left: 20px; margin: 24px 0 32px; color: var(--muted); font-size: 14px; line-height: 1.9; max-width: 100ch; }
.transfer-limitations h3 { font-size: 16px; }
.transfer-source-links { display: flex; flex-wrap: wrap; gap: 16px 28px; margin: 20px 0; font-size: 14px; }
.transfer-limitations > p { color: var(--muted); font-size: 12px; line-height: 1.9; }
.transfer-sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
@media (max-width: 1050px) {
  .transfer-verdict { grid-template-columns: minmax(0,1fr); gap: 24px; }
  .transfer-protocol-facts { grid-template-columns: repeat(3,minmax(0,1fr)); }
  .transfer-protocol-facts dd span { display: inline; margin-left: 8px; }
  .transfer-section-heading { flex-wrap: wrap; }
  .transfer-group { padding-inline: 24px; }
  .transfer-rate { flex-wrap: wrap; gap: 6px 12px; }
  .transfer-rate b { display: none; }
}
@media (max-width: 800px) {
  .transfer-reference-body,.transfer-context-grid { grid-template-columns: minmax(0,1fr); }
  .transfer-followup { padding-left: 0; padding-top: 32px; border-left: 0; border-top: 1px solid var(--line); }
  .transfer-candidate-list { grid-template-columns: repeat(2,minmax(0,1fr)); }
  .transfer-run-table th,.transfer-run-table td { padding-inline: 10px; }
}
@media (max-width: 680px) {
  .transfer-page { gap: 24px; }
  .transfer-heading { align-items: flex-start; flex-direction: column; gap: 20px; }
  .transfer-heading h1 { font-size: 27px; }
  .transfer-heading p { font-size: 14px; }
  .transfer-download { min-height: 40px; padding: 8px 14px; font-size: 13px; }
  .transfer-tabs { gap: 0; }
  .transfer-tabs > button { padding-inline: 16px; }
  .transfer-tabs > button:first-child { padding-right: 20px; }
  .transfer-tab-panel { gap: 32px; }
  .transfer-comparison,.transfer-references,.transfer-ledger { padding: 24px 20px; }
  .transfer-verdict { padding: 0 0 28px; gap: 24px; }
  .transfer-verdict h2 { font-size: 22px; }
  .transfer-protocol-facts { gap: 16px; }
  .transfer-protocol-facts dd { font-size: 25px; }
  .transfer-protocol-facts dd span { display: block; margin-left: 0; }
  .transfer-section-heading { margin-bottom: 24px; gap: 20px; }
  .transfer-section-heading h2,.transfer-context h2,.transfer-limitations h2 { font-size: 20px; }
  .transfer-scope { width: 100%; }
  .transfer-scope button { flex: 1; padding-inline: 8px; font-size: 12px; }
  .transfer-groups { grid-template-columns: minmax(0,1fr); gap: 28px; }
  .transfer-group,.transfer-group:first-child,.transfer-group:last-child { padding: 0; }
  .transfer-group + .transfer-group { border-left: 0; border-top: 1px solid var(--line); padding-top: 28px; }
  .transfer-group-description { min-height: auto; }
  .transfer-rate { flex-wrap: nowrap; margin: 18px 0; }
  .transfer-rate strong { font-size: 32px; }
  .transfer-rate b { display: block; }
  .transfer-cost > div:first-child { display: flex; }
  .transfer-cost > div:first-child dd { margin-top: 0; font-size: 23px; }
  .transfer-more-metrics summary > span { display: block; flex-basis: 100%; padding-left: 22px; }
  .transfer-extra-table,.transfer-extra-table tbody { display: block; }
  .transfer-extra-table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .transfer-extra-table tr { display: block; padding: 16px 0; border-top: 1px solid var(--line); }
  .transfer-extra-table th,.transfer-extra-table td { display: flex; justify-content: space-between; gap: 16px; padding: 6px 0; border: 0; }
  .transfer-extra-table td::before { content: attr(data-label); color: var(--muted); }
  .transfer-task-pair { grid-template-columns: minmax(0,1fr); gap: 28px; }
  .transfer-reference-body { gap: 28px; }
  .transfer-candidate-list { grid-template-columns: minmax(0,1fr); }
  .transfer-reference-text { padding: 24px 20px; }
  .transfer-reference-text dd { font-size: 14px; }
  .transfer-run-filters { gap: 16px; }
  .transfer-run-filters label { width: calc(50% - 8px); }
  .transfer-run-filters p { width: 100%; margin: 0; }
  .transfer-run-table,.transfer-run-table tbody { display: block; }
  .transfer-run-table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .transfer-run-table tr { display: grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); gap: 8px 16px; padding: 20px 0; border-bottom: 1px solid var(--line); }
  .transfer-run-table th,.transfer-run-table td { padding: 4px 0; border: 0; min-width: 0; }
  .transfer-run-table tbody th { display: flex; flex-wrap: wrap; align-items: baseline; gap: 4px 8px; }
  .transfer-run-table small { display: inline; margin: 0; }
  .transfer-run-table td[data-label] { display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 4px 8px; font-size: 13px; }
  .transfer-run-table td[data-label]::before { content: attr(data-label); color: var(--muted); font-size: 12px; }
  .transfer-run-action { grid-column: 1 / -1; text-align: right; }
  .transfer-run-action button { padding: 6px 0; min-height: 40px; }
  .transfer-run-table .transfer-detail-row { display: block; padding: 0; }
  .transfer-detail-row > td { display: block; }
  .transfer-expanded-row { background: transparent; }
  .transfer-context dl > div { grid-template-columns: 90px minmax(0,1fr); gap: 12px; }
  .transfer-followup-baseline { gap: 20px; }
}
@media (max-width: 520px) {
  .transfer-tabs { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); overflow: visible; }
  .transfer-tabs > button,.transfer-tabs > button:first-child { justify-content: center; min-height: 48px; padding: 8px 2px; font-size: 13px; }
  .transfer-tab-count { display: none; }
}
@media (max-width: 360px) {
  .transfer-tabs > button,.transfer-tabs > button:first-child { font-size: 12px; }
}
</style>
