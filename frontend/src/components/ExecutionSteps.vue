<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import type { TaskStatusResponse, TaskStep } from '../api/contracts'
import { downloadExecution } from '../features/taskExport'
import { originalDefect, testCounts, testOutcome, testPhase } from '../features/testPresentation'
import AppIcon from './AppIcon.vue'
const props = withDefaults(defineProps<{ task: TaskStatusResponse; steps: TaskStep[]; mock: boolean; stepsLoaded?: boolean; loadError?: string; testSourceAvailable?: boolean }>(), { stepsLoaded: true, loadError: '' })
const filter = ref('all')
const expanded = ref(new Set<number>())
const downloadError = ref('')
const terminal = computed(() => !['pending', 'running'].includes(props.task.status))
const awaitingSteps = computed(() => !props.stepsLoaded || props.steps.length < props.task.steps_completed)
const countsKnown = computed(() => !awaitingSteps.value && !props.loadError)
const unsuccessful = computed(() => props.steps.filter(step => !step.result.success))
const visible = computed(() => filter.value === 'unsuccessful' ? unsuccessful.value : props.steps)
const allExpanded = computed(() => visible.value.length > 0 && visible.value.every(step => expanded.value.has(step.sequence)))
watch(() => props.task.task_id, () => { expanded.value = new Set(); filter.value = 'all'; downloadError.value = '' })
function toggle(sequence: number) { if (expanded.value.has(sequence)) expanded.value.delete(sequence); else expanded.value.add(sequence) }
function toggleAll() {
  const collapse = allExpanded.value
  visible.value.forEach(step => { if (collapse) expanded.value.delete(step.sequence); else expanded.value.add(step.sequence) })
}
function download() {
  downloadError.value = ''
  try { downloadExecution(props.task, props.steps, props.mock, props.stepsLoaded) }
  catch { downloadError.value = '下载未能开始，请重试或检查浏览器下载设置。' }
}
const labels: Record<string, string> = { list_files: '查看项目结构', read_file: '读取源代码', write_file: '修改工作副本', run_tests: '运行测试', run_command: '执行受控命令' }
const testLabels = { before: '修复前检查', during: '修复过程测试', final: '程序最终验证' }
function testExplanation(step: TaskStep) {
  if (!step.result.success && step.result.error_code !== 'TEST_FAILED') return '本次测试执行发生异常，请检查错误和原始输出；不能据此判断代码是否修复成功。'
  if (testPhase(step, props.steps) === 'before') return '这是修改代码前的检查，用来定位原始缺陷。失败记录会保留，后续修复情况请看任务的最终结果。'
  if (testPhase(step, props.steps) === 'final') return '这是程序独立执行的验证。若有多次验证，任务最终结论以最后一次为准。'
  return '这是修复过程中的一次测试。它反映当时的代码状态，最终结论请看程序最终验证。'
}
function time(value: string) { return new Date(value).toLocaleString('zh-CN', { hour12: false }) }
</script>
<template>
  <section class="panel execution-panel" aria-labelledby="steps-title">
    <div class="panel-heading split"><div class="heading-inline"><AppIcon name="code" /><h2 id="steps-title">执行过程</h2><span v-if="countsKnown || steps.length" class="count-chip">{{ countsKnown ? steps.length : `已读取 ${steps.length}` }}</span></div><span class="text-muted" role="status">{{ loadError ? '记录读取失败' : awaitingSteps ? '正在读取记录' : terminal ? '执行已结束' : task.status === 'pending' ? '等待开始' : '自动更新中' }}</span></div>
    <div class="execution-toolbar">
      <label class="step-filter">步骤筛选<select v-model="filter" :disabled="!countsKnown && !steps.length"><option value="all">全部步骤{{ countsKnown ? `（${steps.length}）` : '' }}</option><option value="unsuccessful">未成功{{ countsKnown ? `（${unsuccessful.length}）` : '' }}</option></select></label>
      <div class="execution-actions"><button type="button" class="button secondary small" :disabled="!visible.length" @click="toggleAll">{{ allExpanded ? '收起全部' : '展开全部' }}</button><button type="button" class="button secondary small" @click="download"><AppIcon name="file" :size="16" />下载执行记录</button></div>
    </div>
    <p class="execution-export-note">下载包含任务状态和全部已读取步骤，不受筛选影响；未结束或未读全时会标记为不完整。</p>
    <p v-if="downloadError" class="error-notice" role="alert">{{ downloadError }}</p>
    <p v-if="loadError" class="error-notice" role="alert">执行步骤读取失败：{{ loadError }}。已读取的内容保留显示。</p>
    <p v-else-if="awaitingSteps && steps.length" class="field-hint" role="status">正在读取执行步骤，已读取的内容保留显示…</p>
    <div v-if="!steps.length" class="empty-state" role="status"><AppIcon name="clock" :size="30" /><h3>{{ loadError ? '执行步骤暂不可用' : awaitingSteps ? '正在读取执行步骤…' : terminal ? '没有已完成的工具步骤' : '等待第一步执行完成' }}</h3><p>{{ loadError ? '读取失败不代表没有执行步骤，请重新读取。' : awaitingSteps ? '任务状态已读取，正在获取过程记录。' : terminal ? '请查看上方的任务结果或错误说明。' : '工具调用结束后，执行结果会显示在这里。' }}</p></div>
    <div v-else-if="!visible.length" class="empty-state" role="status"><AppIcon name="check" :size="28" /><h3>{{ countsKnown ? '当前没有未成功的步骤' : '已读取内容中没有符合筛选的步骤' }}</h3><p>可切换到全部步骤查看执行过程；最终修复情况以上方结果为准。</p></div>
    <ol v-else class="execution-list">
      <li v-for="step in visible" :key="step.sequence" :value="step.sequence">
        <div class="step-marker" :class="{ 'step-failed': !step.result.success && !originalDefect(step, steps), 'step-original-defect': originalDefect(step, steps) }">{{ step.sequence }}</div>
        <details class="step-detail" :open="expanded.has(step.sequence)">
          <summary @click.prevent="toggle(step.sequence)">
            <div class="step-title">
              <strong>{{ step.call.name === 'run_tests' ? testLabels[testPhase(step, steps)] : labels[step.call.name] ?? step.call.name }}</strong>
              <code class="tool-name">{{ step.call.name }}</code>
            </div>
            <time class="step-time" :datetime="step.completed_at">{{ time(step.completed_at) }}</time>
            <span class="step-outcome" :class="step.result.success ? 'text-success' : originalDefect(step, steps) ? 'text-warning' : 'text-danger'">
              {{ testOutcome(step, steps) }}<AppIcon name="chevron" :size="16" />
            </span>
          </summary>
          <div class="step-content">
            <p v-if="step.call.name === 'run_tests'" class="step-explanation">{{ testExplanation(step) }}</p>
            <p v-if="step.call.name === 'run_tests' && testSourceAvailable"><RouterLink :to="`/tasks/${task.task_id}/tests`" class="source-entry-link"><AppIcon name="code" :size="17" />查看测试源码</RouterLink></p>
            <p v-if="testCounts(step.result)" class="step-test-counts">共 {{ testCounts(step.result)!.tests }} 项测试 · 失败 {{ testCounts(step.result)!.failures }} 项 · 异常 {{ testCounts(step.result)!.errors }} 项 · 跳过 {{ testCounts(step.result)!.skipped }} 项</p>
            <h3 class="output-label">调用参数</h3><pre class="parameter-output" tabindex="0" aria-label="调用参数">{{ JSON.stringify(step.call.arguments, null, 2) }}</pre>
            <h3 class="output-label">执行输出</h3><pre class="tool-output" tabindex="0" aria-label="执行输出">{{ step.result.output || '无文本输出' }}</pre>
            <p v-if="step.result.metadata.truncated" class="warning-notice">输出已被工具截断，当前展示部分内容。</p>
            <p v-if="step.result.error_message" class="step-error">{{ step.result.error_code }}：{{ step.result.error_message }}</p>
          </div>
        </details>
      </li>
    </ol>
    <div v-if="!terminal" class="execution-footnote"><span class="activity-dot"></span>等待后续步骤。中间一次工具失败不代表最终修复失败。</div>
  </section>
</template>

<style scoped>
.execution-panel { --gutter: 24px; }
.panel-heading { flex-wrap: wrap; }
.panel-heading .text-muted, .step-filter, .step-filter select, .execution-export-note { font-size: 13px; }
.execution-toolbar { padding: 20px var(--gutter) 8px; }
.execution-export-note, .execution-panel > .field-hint { padding: 0 var(--gutter); margin: 0; }
.execution-panel > .error-notice { margin-inline: var(--gutter); }
.execution-list { padding: 12px var(--gutter) 20px; }
.execution-list > li { gap: 12px; padding-bottom: 0; }
.execution-list > li:not(:last-child)::before { top: 48px; bottom: -16px; left: 15px; }
.step-marker {
  margin-top: 16px;
  width: 32px;
  height: 32px;
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.step-detail { border: 0; border-radius: 0; }
.execution-list li + li .step-detail { border-top: 1px solid var(--line); }
.step-detail > summary {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto 140px;
  min-height: 64px;
  padding: 12px;
  border-radius: 8px;
  cursor: pointer;
}
.step-detail[open] > summary { margin-bottom: 0; border-bottom: 0; border-radius: 8px; }
.step-detail summary .step-title { gap: 4px 12px; min-width: 0; overflow-wrap: anywhere; }
.step-detail summary strong { font-size: 15px; }
.tool-name { font-size: 13px; }
.step-time { font-size: 13px; padding: 0; font-variant-numeric: tabular-nums; }
.step-outcome { justify-content: flex-end; font-size: 14px; gap: 8px; font-weight: 500; }
.step-outcome svg { color: var(--muted); }
.step-content { padding: 16px 12px 20px; overflow-wrap: anywhere; }
.step-content p { margin: 0 0 12px; padding: 0; font-size: 14px; line-height: 1.7; }
.step-content .warning-notice { padding: 12px; }
.step-content > :last-child { margin-bottom: 0; }
.output-label { padding: 0 0 8px; font-size: 13px; }
.parameter-output, .tool-output { margin: 0 0 16px; padding: 16px; border-radius: 8px; font-size: 13px; max-width: 100%; }
.parameter-output { color: var(--ink); }
.execution-footnote { padding: 0 var(--gutter) 20px; font-size: 13px; }
@media (max-width: 760px) {
  .execution-panel { --gutter: 16px; }
  .execution-list > li { gap: 8px; }
  .step-detail > summary { grid-template-columns: minmax(0, 1fr) auto; gap: 6px 8px; padding-inline: 8px; }
  .step-detail summary .step-title { align-items: flex-start; flex-direction: column; }
  .step-time { grid-column: 1 / -1; grid-row: 2; font-size: 12px; }
  .step-outcome { font-size: 13px; white-space: normal; }
  .step-content { padding-inline: 0; }
  .parameter-output, .tool-output { padding: 12px; font-size: 12px; }
}
@media (max-width: 460px) {
  .step-filter { width: 100%; }
  .step-filter select { flex: 1; min-width: 0; }
  .execution-actions .button { flex: 1 1 auto; min-height: 44px; }
  .step-detail > summary { grid-template-columns: minmax(0, 1fr); }
  .step-outcome { justify-content: space-between; }
}
</style>
