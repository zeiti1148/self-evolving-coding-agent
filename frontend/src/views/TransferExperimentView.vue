<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { conditions, experiment, groupMetrics, type TransferTrial } from '../features/transferExperiment'
import snapshotUrl from '../data/transferExperiment.json?url'
import AppIcon from '../components/AppIcon.vue'
import TransferOutcome from '../components/TransferOutcome.vue'
import TransferUsageChart from '../components/TransferUsageChart.vue'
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
async function inspectRun(run: TransferTrial) {
  activeTab.value = 'runs'
  runCase.value = run.caseId
  runCondition.value = run.condition
  expandedRun.value = run.id
  await nextTick()
  const action = document.getElementById('trial-' + run.id)
  action?.focus({ preventScroll: true })
  action?.closest('tr')?.scrollIntoView?.({ block: 'start' })
}
async function returnToOverview(id: string) {
  activeTab.value = 'overview'
  await nextTick()
  const cell = document.getElementById('outcome-' + id)
  cell?.focus({ preventScroll: true })
  cell?.scrollIntoView?.({ block: 'center' })
}
function toggleRun(id: string) { expandedRun.value = expandedRun.value === id ? null : id }
watch([runCase, runCondition], () => { expandedRun.value = null }, { flush: 'sync' })
watch(referenceCase, () => { referenceId.value = null })
</script>

<template>
  <div class="transfer-page">
    <header class="transfer-heading">
      <h1>经验迁移实验</h1>
      <p>修好一个 bug 后积累的经验，能帮 Agent 修好另一个相关的新 bug 吗？</p>
      <a class="button secondary transfer-download" :href="snapshotUrl" download="experience-transfer-2026-12-01.json" data-testid="transfer-download"><AppIcon name="download" :size="17" />下载脱敏数据</a>
    </header>

    <div class="transfer-tabs" role="tablist" aria-label="实验结果章节">
      <button v-for="(tab, index) in tabs" :id="`transfer-tab-${tab.id}`" :key="tab.id" type="button" role="tab" :aria-selected="activeTab === tab.id" :aria-controls="`transfer-panel-${tab.id}`" :tabindex="activeTab === tab.id ? 0 : -1" @click="activeTab = tab.id" @keydown="onTabKeydown($event, index)">{{ tab.label }}<span v-if="'count' in tab" class="transfer-tab-count">{{ tab.count }}</span></button>
    </div>

    <div id="transfer-panel-overview" v-show="activeTab === 'overview'" class="transfer-tab-panel" role="tabpanel" aria-labelledby="transfer-tab-overview" tabindex="0">
    <TransferOutcome :case-label="caseLabel" @inspect="inspectRun" />

    <section class="transfer-comparison" aria-labelledby="transfer-comparison-title" data-testid="transfer-comparison">
      <div class="transfer-section-heading">
        <div><h2 id="transfer-comparison-title">三组修复对比</h2><p>代码、模型与决策预算相同。仅统计修复阶段。</p></div>
        <div class="transfer-scope" role="group" aria-label="比较任务范围">
          <button type="button" :aria-pressed="scope === ''" @click="scope = ''">全部任务</button>
          <button v-for="item in experiment.cases" :key="item.id" type="button" :aria-pressed="scope === item.id" @click="scope = item.id">{{ caseLabel(item.id) }}</button>
        </div>
      </div>
      <TransferUsageChart :groups="metrics" />
      <details class="transfer-more-metrics">
        <summary>更多指标<span>token 合计、决策轮数与耗时</span></summary>
        <div class="transfer-extra-table-wrap"><table class="transfer-extra-table"><caption class="transfer-sr-only">当前任务范围的补充指标</caption><thead><tr><th scope="col">经验条件</th><th scope="col">修复 token 合计</th><th scope="col">平均提取 token</th><th scope="col">平均决策轮数</th><th scope="col">平均总耗时</th></tr></thead><tbody><tr v-for="group in metrics" :key="group.condition"><th scope="row">{{ conditionLabel(group.condition) }}</th><td data-label="修复 token 合计">{{ number(group.repairTokensTotal) }}</td><td data-label="平均提取 token">{{ number(group.meanExtractionTokens, 1) }}</td><td data-label="平均决策轮数">{{ number(group.meanDecisions, 1) }} 轮</td><td data-label="平均总耗时">{{ number(group.meanSeconds, 1) }} 秒</td></tr></tbody></table></div>
      </details>
      <div class="transfer-comparison-note">
        <strong>与无经验组配对比较，两种选取方式各有 {{ pairedCount }} 对持平，0 对获益，0 对受损。</strong>
        <p>同一任务的同一次重复配为一对。目标测试和回归测试必须全部通过，数量一致且无跳过。所有运行都计入分母。</p>
      </div>
      <p class="transfer-accounting">总耗时包含经验提取和独立终验。预选经验由助手挑选，<strong>不是独立人类专家实验</strong>。</p>
    </section>

    <section class="transfer-study-design" aria-labelledby="transfer-design-title">
      <div class="transfer-section-heading"><div><h2 id="transfer-design-title">实验任务与初始测试</h2><p>两个任务均为新构造的小项目。原始缺陷和公开测试在运行前已固定。</p></div></div>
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
      <div class="transfer-section-heading"><div><h2 id="transfer-runs-title">18 次真实运行</h2><p>按任务和经验条件筛选，展开记录可核对测试与补丁。</p></div><span class="transfer-result-count" role="status">显示 {{ filteredRuns.length }} / {{ experiment.trials.length }} 次</span></div>
      <div class="transfer-run-filters"><label for="transfer-run-case">任务<select id="transfer-run-case" v-model="runCase"><option value="">全部任务</option><option v-for="item in experiment.cases" :key="item.id" :value="item.id">{{ caseLabel(item.id) }}</option></select></label><label for="transfer-run-condition">经验条件<select id="transfer-run-condition" v-model="runCondition"><option value="">全部条件</option><option v-for="condition in conditions" :key="condition.id" :value="condition.id">{{ condition.label }}</option></select></label><p>筛选仅影响运行记录。</p></div>
      <div class="transfer-run-table-wrap">
        <table class="transfer-run-table"><caption class="transfer-sr-only">已完成的经验迁移实验运行记录</caption><thead><tr><th scope="col">任务 / 重复</th><th scope="col">经验条件</th><th scope="col">结果</th><th scope="col">修复 token</th><th scope="col">决策轮数</th><th scope="col">总耗时</th><th scope="col">证据</th></tr></thead><tbody>
          <template v-for="run in filteredRuns" :key="run.id">
            <tr data-testid="transfer-run-row" :class="{ 'transfer-expanded-row': expandedRun === run.id }"><th scope="row"><span>{{ caseLabel(run.caseId) }}</span><small>第 {{ run.repetition }} 次</small></th><td data-label="经验条件">{{ conditionLabel(run.condition) }}</td><td data-label="结果"><span :class="run.outcome === 'passed' ? 'transfer-run-success' : 'transfer-run-failure'">{{ run.outcome === 'passed' ? '通过' : '未通过' }}</span></td><td data-label="修复 token">{{ number(run.repairTokens) }}</td><td data-label="决策轮数">{{ number(run.decisions) }}</td><td data-label="总耗时">{{ number(run.elapsedMs == null ? null : run.elapsedMs / 1000, 1) }} 秒</td><td class="transfer-run-action"><button :id="'trial-' + run.id" type="button" :aria-expanded="expandedRun === run.id" :aria-controls="`transfer-detail-${run.id}`" :aria-label="`${expandedRun === run.id ? '收起' : '展开'}${caseLabel(run.caseId)}${conditionLabel(run.condition)}第${run.repetition}次运行证据`" @click="toggleRun(run.id)">{{ expandedRun === run.id ? '收起' : '查看证据' }} <span aria-hidden="true">{{ expandedRun === run.id ? '−' : '+' }}</span></button></td></tr>
            <tr v-if="expandedRun === run.id" class="transfer-detail-row">
              <td colspan="7">
                <TransferRunDetails :id="'transfer-detail-' + run.id" :run="run" @overview="returnToOverview(run.id)" />
              </td>
            </tr>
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
.transfer-page { display: grid; gap: 24px; min-width: 0; font-size: 14px; line-height: 1.75; }
.transfer-heading { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 6px 16px; align-items: center; }
.transfer-heading h1 { font-size: 29px; }
.transfer-heading p { color: var(--muted); line-height: 1.7; }
.transfer-download { grid-area: 1 / 2 / 3 / 3; }
.transfer-tabs { display: flex; gap: 32px; border-bottom: 1px solid var(--line); min-width: 0; margin-top: -4px; }
.transfer-tabs > button { display: flex; align-items: center; gap: 8px; padding: 12px 2px; margin-bottom: -1px; border-bottom: 2px solid transparent; background: transparent; color: var(--muted); font-size: 15px; font-weight: 600; line-height: 1.5; white-space: nowrap; }
.transfer-tabs > button:hover { color: var(--ink); }
.transfer-tabs > button[aria-selected=true] { color: var(--accent); border-bottom-color: currentColor; }
.transfer-tabs > button:focus-visible { outline-offset: -3px; }
.transfer-tab-count { padding: 0 7px; background: var(--hover); border-radius: 8px; font-size: 12px; }
.transfer-tab-panel { display: grid; gap: 24px; min-width: 0; }
.transfer-comparison,.transfer-references,.transfer-ledger,.transfer-study-design,.transfer-context-grid,.transfer-limitations { min-width: 0; padding: 28px 32px; background: var(--surface); border: 1px solid var(--line); border-radius: 16px; box-shadow: var(--panel-shadow); }
.transfer-section-heading { display: flex; justify-content: space-between; align-items: center; gap: 18px; margin-bottom: 24px; }
.transfer-section-heading h2,.transfer-context h2,.transfer-limitations h2 { font-size: 20px; line-height: 1.5; }
.transfer-section-heading p { margin-top: 5px; font-size: 13px; color: var(--muted); }
.transfer-scope,.transfer-reference-tabs { display: inline-flex; flex-wrap: wrap; gap: 4px; padding: 4px; background: var(--surface-soft); border-radius: 7px; }
.transfer-scope button,.transfer-reference-tabs button { background: transparent; color: var(--muted); padding: 8px 14px; min-height: 40px; border-radius: 5px; font-size: 13px; white-space: nowrap; }
.transfer-scope button[aria-pressed=true],.transfer-reference-tabs button[aria-pressed=true] { background: var(--surface); color: var(--accent); font-weight: 600; box-shadow: 0 1px 3px var(--line); }
.transfer-scope button:hover,.transfer-reference-tabs button:hover { color: var(--accent); }
.transfer-more-metrics { margin-top: 20px; border-block: 1px solid var(--line); }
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
.transfer-comparison-note { font-size: 13px; margin-top: 16px; line-height: 1.9; }
.transfer-comparison-note strong { font-weight: 600; }
.transfer-comparison-note p { margin-top: 4px; color: var(--muted); max-width: 100ch; }
.transfer-accounting { font-size: 12px; line-height: 1.9; color: var(--muted); }
.transfer-comparison > .transfer-accounting { margin-top: 4px; }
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
.transfer-expanded-row { scroll-margin-block-start: 24px; }
.transfer-limitations ul { display: grid; gap: 12px; padding-left: 20px; margin: 24px 0 32px; color: var(--muted); font-size: 14px; line-height: 1.9; max-width: 100ch; }
.transfer-limitations h3 { font-size: 16px; }
.transfer-source-links { display: flex; flex-wrap: wrap; gap: 16px 28px; margin: 20px 0; font-size: 14px; }
.transfer-limitations > p { color: var(--muted); font-size: 12px; line-height: 1.9; }
.transfer-sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
@media (max-width: 1050px) {
  .transfer-section-heading { flex-wrap: wrap; }
}
@media (max-width: 800px) {
  .transfer-reference-body,.transfer-context-grid { grid-template-columns: minmax(0,1fr); }
  .transfer-followup { padding-left: 0; padding-top: 32px; border-left: 0; border-top: 1px solid var(--line); }
  .transfer-candidate-list { grid-template-columns: repeat(2,minmax(0,1fr)); }
  .transfer-run-table th,.transfer-run-table td { padding-inline: 10px; }
}
@media (max-width: 680px) {
  .transfer-page,.transfer-tab-panel { gap: 16px; }
  .transfer-heading { gap: 8px; }
  .transfer-heading h1 { font-size: 26px; }
  .transfer-heading p { grid-column: 1 / -1; }
  .transfer-download { grid-row: 1; min-height: 40px; padding: 8px 12px; font-size: 13px; }
  .transfer-tabs { justify-content: space-between; gap: 8px; }
  .transfer-tabs > button { font-size: 14px; }
  .transfer-comparison,.transfer-references,.transfer-ledger,.transfer-study-design,.transfer-context-grid,.transfer-limitations { padding: 20px 16px; }
  .transfer-section-heading { margin-bottom: 18px; gap: 14px; }
  .transfer-section-heading h2,.transfer-context h2,.transfer-limitations h2 { font-size: 20px; }
  .transfer-scope { width: 100%; }
  .transfer-scope button { flex: 1; padding-inline: 8px; font-size: 12px; }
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
  .transfer-tabs { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)) minmax(0,1.2fr); gap: 2px; }
  .transfer-tabs > button,.transfer-tabs > button:first-child { justify-content: center; min-height: 48px; padding: 8px 2px; font-size: 13px; }
  .transfer-tab-count { display: none; }
}
@media (max-width: 360px) {
  .transfer-heading h1 { font-size: 22px; }
  .transfer-download { font-size: 12px; gap: 4px; padding-inline: 7px; }
  .transfer-tabs > button,.transfer-tabs > button:first-child { font-size: 12px; }
}
</style>
