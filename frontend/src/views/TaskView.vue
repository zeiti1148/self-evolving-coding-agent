<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useApiContext } from '../api/context'
import type { TaskStatusResponse, TaskStep } from '../api/contracts'
import { createTaskPoller } from '../features/taskPoller'
import AppIcon from '../components/AppIcon.vue'
import StatusBadge from '../components/StatusBadge.vue'
import ResultSummary from '../components/ResultSummary.vue'
import ExecutionSteps from '../components/ExecutionSteps.vue'
import AgentTimeline from '../components/AgentTimeline.vue'
import TaskEvidencePanel from '../components/TaskEvidencePanel.vue'
import TaskMetricsPanel from '../components/TaskMetricsPanel.vue'
const route = useRoute()
const { api, mock } = useApiContext()
const testSourceAvailable = !mock && !!api.listTestSources && !!api.getTestSource
const codeDiffAvailable = !mock && !!api.listCodeChanges && !!api.getCodeDiff
const taskId = computed(() => String(route.params.taskId ?? ''))
const task = shallowRef<TaskStatusResponse | null>(null)
const steps = shallowRef<TaskStep[]>([])
const error = ref('')
const loading = ref(true)
const copied = ref(false)
const stepsLoaded = ref(false)
const stepsError = ref('')
let copyTimer: ReturnType<typeof setTimeout> | undefined
const poller = createTaskPoller(api, {
  onSnapshot(status, completed, loaded) { task.value = status; if (loaded || completed.length) steps.value = completed; stepsLoaded.value = loaded; stepsError.value = ''; loading.value = false; error.value = '' },
  onError(cause) { error.value = cause.message; stepsError.value = cause.message; loading.value = false; stepsLoaded.value = false },
})
const terminal = computed(() => task.value && !['pending', 'running'].includes(task.value.status))
watch(taskId, id => { task.value = null; steps.value = []; stepsLoaded.value = false; stepsError.value = ''; error.value = ''; loading.value = true; poller.start(id) }, { immediate: true })
onBeforeUnmount(() => { poller.stop(); clearTimeout(copyTimer) })
function retry() { error.value = ''; stepsError.value = ''; stepsLoaded.value = false; loading.value = true; poller.retry() }
async function copyId() {
  try { await navigator.clipboard.writeText(taskId.value); copied.value = true; copyTimer = setTimeout(() => { copied.value = false }, 1800) }
  catch { error.value = '复制不可用，请手动选择任务 ID。' }
}
function time(value: string | null) { return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '—' }
</script>
<template>
  <div class="page-heading">
    <h1>任务执行</h1>
    <p>查看修复进度、最终验证结果和每一步工具调用。</p>
    <RouterLink to="/" class="button secondary"><AppIcon name="plus" :size="17" />新建任务</RouterLink>
  </div>
  <div class="task-sections">
    <section class="task-overview panel" aria-labelledby="task-title">
      <div class="task-identity">
        <span class="section-icon"><AppIcon name="terminal" :size="22" /></span>
        <div>
          <div class="task-title">
            <h2 id="task-title">代码修复任务</h2>
            <StatusBadge v-if="task" :status="task.status" />
            <span v-else class="text-muted">{{ loading ? '正在读取…' : '暂不可用' }}</span>
          </div>
          <div class="task-id">
            <code>{{ taskId }}</code>
            <button type="button" class="text-button" @click="copyId">{{ copied ? '已复制' : '复制 ID' }}</button>
          </div>
        </div>
      </div>
      <div v-if="task" class="task-metadata">
        <div><span>创建时间</span><strong>{{ time(task.created_at) }}</strong></div>
        <div><span>开始时间</span><strong>{{ time(task.started_at) }}</strong></div>
        <div><span>{{ terminal ? '结束时间' : '已完成步骤' }}</span><strong>{{ terminal ? time(task.finished_at) : `${task.steps_completed} 步` }}</strong></div>
      </div>
    </section>
    <div v-if="error" class="error-notice error-with-action" role="alert"><span>{{ error }}</span><button class="button secondary small" type="button" @click="retry">重新读取</button></div>
    <div v-if="loading && !task" class="panel empty-state" role="status"><AppIcon name="clock" :size="28" /><p>正在读取任务状态…</p></div>
    <template v-if="task">
      <ResultSummary v-if="task.result" :result="task.result" :test-source-available="testSourceAvailable" :code-diff-available="codeDiffAvailable" @updated="retry"><template v-if="!mock" #evidence><TaskEvidencePanel :task-id="taskId" :status="task.status" :steps-completed="task.steps_completed" /></template></ResultSummary>
      <section v-else-if="terminal" class="panel result-body"><h2>任务未完成</h2><p class="error-notice">{{ task.error_message || '任务已结束，但没有返回完整执行结果。' }}</p><p class="text-muted">没有最终测试证据，不能确认修复成功。</p></section>
      <TaskMetricsPanel :task-id="taskId" :status="task.status" :steps-completed="task.steps_completed" />
      <AgentTimeline :task-id="taskId" :status="task.status" />
      <ExecutionSteps :task="task" :steps="steps" :mock="mock" :steps-loaded="stepsLoaded" :load-error="stepsError" :test-source-available="testSourceAvailable" />
    </template>
  </div>
</template>

<style scoped>
.page-heading { display: grid; grid-template-columns: minmax(0, 1fr) auto; align-items: center; gap: 6px 16px; }
.page-heading p { margin-top: 0; }
.page-heading .button { grid-area: 1 / 2 / 3 / 3; }
@media (max-width: 680px) {
  .page-heading .button { grid-row: 1; }
  .page-heading p { grid-column: 1 / -1; }
}
.task-sections { display: grid; grid-template-columns: minmax(0, 1fr); gap: 24px; }
.task-sections > .panel, .task-sections > .error-notice { margin: 0; }
.task-overview {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(510px, 1.3fr);
  padding: 24px;
  gap: 24px;
}
.task-title, .task-id { display: flex; flex-flow: row wrap; align-items: center; gap: 4px 12px; }
.task-id { margin-top: 4px; }
.task-id .text-button { min-height: 32px; font-size: 13px; }
.task-identity .section-icon { width: 44px; height: 44px; }
.task-metadata { padding: 0; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.task-metadata > div { border-inline-start: 1px solid var(--line); padding-inline-start: 16px; }
.task-metadata span { font-size: 13px; }
.task-metadata strong { font-size: 14px; overflow-wrap: anywhere; }
@media (max-width: 1024px) {
  .task-overview { grid-template-columns: minmax(0, 1fr); gap: 16px; }
  .task-metadata { border-top: 1px solid var(--line); padding-top: 16px; }
  .task-metadata > div:first-child { border: 0; padding: 0; }
}
@media (max-width: 680px) {
  .task-sections { gap: 16px; }
  .task-overview { padding: 16px; }
  .task-identity .section-icon { display: none; }
  .task-id .text-button { min-height: 40px; }
  .task-metadata { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .task-metadata > div { padding: 0; border: 0; }
  .task-metadata span { flex-shrink: 0; }
  .task-metadata strong { text-align: right; }
}
</style>
