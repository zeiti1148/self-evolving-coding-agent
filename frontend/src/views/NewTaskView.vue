<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useApiContext } from '../api/context'
import type { ExecutionMode, ExperienceRecovery, MockScenario, RegisteredProject } from '../api/contracts'
import AppIcon from '../components/AppIcon.vue'
import ProjectUpload from '../components/ProjectUpload.vue'
const context = useApiContext()
const router = useRouter()
const route = useRoute()
const recoveryId = typeof route.query.knowledge_recovery_id === 'string' ? route.query.knowledge_recovery_id : ''
const recovery = ref<ExperienceRecovery | null>(null), recoveryError = ref(''), loadingRecovery = ref(!!recoveryId)
const projectMode = ref(context.mock || !context.api.uploadProject ? 'registered' : 'upload')
const uploaded = ref<RegisteredProject | null>(null)
function uploadedReady(project: RegisteredProject | null) { uploaded.value = project }
const description = ref('')
const descriptionField = ref<HTMLTextAreaElement>()
const maxSteps = ref<number | string>(20)
const executionMode = ref<ExecutionMode>('single')
const scenario = ref<MockScenario>('success')
const submitting = ref(false)
const error = ref('')
const greetingExample = '修复 GreetingService.greet 方法的空指针问题：当 name 为 null 时返回 "Hello, guest!"，保持普通字符串的问候行为不变，并运行测试验证。'
const projects = ref<RegisteredProject[]>([{ id: context.projectId, label: context.projectLabel, language: 'java',
  repository_id: context.projectId, source_revision: null, task_example: greetingExample }])
const projectId = ref(context.projectId)
const loadingProjects = ref(false)
const projectError = ref('')
const languages = { python: 'Python', java: 'Java', go: 'Go', cpp: 'C++' }
const runners = { python: 'pytest', java: 'Maven / JUnit', go: 'go test', cpp: 'CMake / CTest' }
const selectedProject = computed(() => {
  if (projectMode.value === 'upload') return uploaded.value
  if (loadingProjects.value || projectError.value) return null
  return projects.value.find(project => project.id === projectId.value)
})
const canSubmit = computed(() => !!selectedProject.value && !submitting.value && !loadingRecovery.value && !recoveryError.value)
let controller: AbortController | undefined
let projectController: AbortController | undefined
let recoveryController: AbortController | undefined
async function loadRecovery() {
  if (!recoveryId || !context.api.getExperienceRecovery) { loadingRecovery.value = false; return }
  recoveryController?.abort(); const active = new AbortController(); recoveryController = active
  loadingRecovery.value = true; recoveryError.value = ''
  try {
    const value = await context.api.getExperienceRecovery(recoveryId, active.signal)
    if (active.signal.aborted) return
    if (!['needs_evidence', 'needs_confirmation', 'failed'].includes(value.state) || value.task_id) throw new Error('此补证请求已关联任务或状态已改变，请回到经验页重新验证。')
    recovery.value = value
    if (!description.value) description.value = `请检查项目是否存在以下问题并完成修复，保留现有业务行为，运行完整测试验证。\n原经验方案：${value.before.summary}\n请核对它是否适用于本项目，并记录实际修复与测试证据。`
  } catch (cause) { if (!active.signal.aborted) recoveryError.value = cause instanceof Error ? cause.message : '读取补证请求失败' }
  finally { if (!active.signal.aborted) loadingRecovery.value = false }
}
async function loadProjects() {
  if (context.mock || !context.api.listProjects) return
  projectController?.abort()
  const active = new AbortController()
  projectController = active
  loadingProjects.value = true; projectError.value = ''
  try {
    const registered = await context.api.listProjects(active.signal)
    if (active.signal.aborted) return
    projects.value = registered
    if (!registered.some(project => project.id === projectId.value)) projectId.value = registered[0]?.id ?? ''
    if (!registered.length) projectError.value = '还没有登记可修复的项目，请先在后端登记项目仓库。'
  } catch (cause) {
    if (!active.signal.aborted) projectError.value = cause instanceof Error ? cause.message : '读取项目目录失败，请重试。'
  } finally { if (!active.signal.aborted) loadingProjects.value = false }
}
onMounted(() => { void loadProjects(); void loadRecovery() })
onBeforeUnmount(() => { controller?.abort(); projectController?.abort(); recoveryController?.abort() })
function fillExample() {
  if (!selectedProject.value?.task_example) return
  description.value = selectedProject.value.task_example
  descriptionField.value?.focus()
}
async function submit() {
  if (!canSubmit.value || !selectedProject.value) return
  error.value = ''
  const task_description = description.value.trim()
  if (!task_description || task_description.length > 50000) { error.value = '请填写 1 至 50000 字的任务描述。'; return }
  const max_steps = Number(maxSteps.value)
  if (!Number.isInteger(max_steps) || max_steps < 1 || max_steps > 100) { error.value = '最大决策轮数必须是 1 至 100 的整数。'; return }
  submitting.value = true
  controller = new AbortController()
  if (context.mock) context.setScenario?.(scenario.value)
  try {
    const task = await context.api.createTask({ task_description, source_project: selectedProject.value.id, max_steps, execution_mode: executionMode.value,
      ...(recovery.value ? { knowledge_recovery_id: recovery.value.id } : {}) }, controller.signal)
    if (!controller.signal.aborted) await router.push(`/tasks/${task.task_id}`)
  } catch (cause) {
    if (!controller.signal.aborted) error.value = cause instanceof Error ? cause.message : '提交失败，请稍后重试。'
  } finally { submitting.value = false }
}
</script>
<template>
  <div class="page-heading">
    <div>
      <h1>新建修复任务</h1>
      <p>选择项目并描述问题，提交后可查看修改过程和测试结果。</p>
    </div>
  </div>
  <section v-if="recoveryId" class="panel recovery-task-context" aria-label="为经验补充验证">
    <strong>本次修复将为已有经验补充验证</strong>
    <p v-if="recovery">修复完成并保存经验后，系统会重复运行测试、审阅与旧经验的关系，并自动判断能否恢复复用。</p>
    <p v-if="loadingRecovery" role="status">正在读取待验证经验…</p>
    <p v-if="recoveryError" class="error-notice" role="alert">
      {{ recoveryError }} <button class="text-button" @click="loadRecovery">重新读取</button>
    </p>
    <RouterLink :to="{ path: '/experiences', query: { view: 'knowledge', card: recovery?.card_id } }">返回经验目录 ↗</RouterLink>
  </section>

  <div class="composer">
    <form class="panel task-form" aria-label="任务配置" novalidate @submit.prevent="submit">
      <div class="task-fields">
        <div class="project-fields">
          <div class="field-row" :class="{ 'upload-mode': projectMode === 'upload' }">
            <div>
              <label for="project-mode">项目来源</label>
              <select id="project-mode" v-model="projectMode" :disabled="submitting">
                <option value="upload">上传自己的项目 ZIP</option>
                <option value="registered">已登记项目</option>
              </select>
            </div>
            <div v-if="projectMode === 'registered'">
              <label for="project">目标项目</label>
              <select id="project" v-model="projectId" :disabled="submitting || loadingProjects || !!projectError">
                <option v-for="project in projects" :key="project.id" :value="project.id">
                  {{ project.label }} · {{ languages[project.language] }}
                </option>
              </select>
            </div>
          </div>
          <KeepAlive>
            <ProjectUpload v-if="projectMode === 'upload'" @ready="uploadedReady" />
          </KeepAlive>
          <template v-if="projectMode === 'registered'">
            <p v-if="loadingProjects" class="field-hint" role="status">正在读取登记项目…</p>
            <div v-if="projectError" class="error-notice error-with-action" role="alert">
              <span>{{ projectError }}</span>
              <button class="button secondary small" type="button" data-testid="retry-projects" @click="loadProjects">重新加载</button>
            </div>
          </template>
        </div>
        <div>
          <div class="label-row">
            <label for="description">任务描述 <span class="required" aria-hidden="true">*</span></label>
            <button v-if="selectedProject?.task_example" class="text-button" type="button" :disabled="submitting" @click="fillExample">
              <AppIcon name="file" :size="15" />填入修复示例
            </button>
          </div>
          <textarea id="description" ref="descriptionField" v-model="description" rows="6" maxlength="50000"
            :disabled="submitting" required placeholder="描述如何复现问题、期望的结果，以及需要保留的原有行为。"
            aria-describedby="description-hint" />
          <div id="description-hint" class="field-hint">
            <span>可附上报错信息或失败的测试用例。</span>
            <span>{{ description.length }} / 50000</span>
          </div>
        </div>
        <div class="execution-fields">
          <div class="field-row" :class="{ 'with-scenario': context.mock }">
            <div>
              <label for="execution-mode">执行模式</label>
              <select id="execution-mode" v-model="executionMode" :disabled="submitting" aria-describedby="execution-hint">
                <option value="single">单 Agent</option>
                <option value="multi">多 Agent 协作</option>
              </select>
            </div>
            <div>
              <label for="max-steps">最大决策轮数 <span>1–100</span></label>
              <input id="max-steps" v-model="maxSteps" type="number" inputmode="numeric" min="1" max="100" step="1" :disabled="submitting" />
            </div>
            <div v-if="context.mock" class="scenario-field">
              <label for="scenario">演示场景</label>
              <select id="scenario" v-model="scenario" :disabled="submitting">
                <option value="success">修复成功并保存经验</option>
                <option value="tests-failed">最终测试未通过</option>
                <option value="stopped">达到上限，停止执行</option>
                <option value="save-failure">修复成功，经验保存失败</option>
                <option value="schedule-error">任务调度失败</option>
              </select>
            </div>
          </div>
          <p id="execution-hint" class="field-hint">
            {{ executionMode === 'multi' ? '诊断、修复和独立复核共享决策轮数。修改通过复核后才会应用。' : '每轮由同一个 Agent 决策，一轮可调用多次工具。' }}
          </p>
        </div>
        <div v-if="error" class="error-notice" role="alert"><AppIcon name="warning" />{{ error }}</div>
      </div>
      <div class="form-footer">
        <span><AppIcon name="shield" :size="17" />原始项目保持不变</span>
        <button class="button primary" type="submit" :disabled="!canSubmit">
          <AppIcon :name="submitting ? 'clock' : 'play'" :size="17" />{{ submitting ? '正在提交…' : '提交任务' }}
        </button>
      </div>
    </form>

    <aside class="task-guide" aria-label="项目与修复流程">
      <section v-if="selectedProject" class="panel project-summary">
        <h2><AppIcon name="code" />当前项目</h2>
        <h3>{{ selectedProject.label }}</h3>
        <dl>
          <div>
            <dt>测试环境</dt>
            <dd>{{ languages[selectedProject.language] }} / {{ runners[selectedProject.language] }}</dd>
          </div>
          <div><dt>仓库</dt><dd><code>{{ selectedProject.repository_id }}</code></dd></div>
          <div v-if="selectedProject.source_revision"><dt>来源版本</dt><dd><code>{{ selectedProject.source_revision }}</code></dd></div>
        </dl>
        <div v-if="selectedProject.task_example" class="example-block">
          <h3>修复示例</h3>
          <p>{{ selectedProject.task_example }}</p>
        </div>
      </section>
      <section v-else class="panel project-summary">
        <h2><AppIcon name="code" />支持的项目类型</h2>
        <dl class="runner-list">
          <div v-for="(language, key) in languages" :key="key">
            <dt>{{ language }}</dt><dd>{{ runners[key] }}</dd>
          </div>
        </dl>
        <p>导入后可查看项目详情，按需调整测试环境和超时时间。</p>
      </section>
      <section class="process">
        <h2>修复流程</h2>
        <ol>
          <li>
            <AppIcon name="terminal" :size="18" />
            <div><h3>定位问题</h3><p>结合代码、测试输出和相关经验，分析错误原因。</p></div>
          </li>
          <li>
            <AppIcon name="check" :size="18" />
            <div><h3>修改与验证</h3><p>Agent 修改工作副本，程序独立运行最终测试。</p></div>
          </li>
          <li>
            <AppIcon name="book" :size="18" />
            <div><h3>保存修复经验</h3><p>记录根因、修复方案和验证方法，供后续任务参考。</p></div>
          </li>
        </ol>
      </section>
    </aside>
  </div>
</template>

<style scoped>
.composer {
  --gutter: clamp(20px, 2.2vw, 30px);
  display: grid;
  grid-template-columns: minmax(0, 1.95fr) minmax(300px, 1fr);
  gap: var(--gutter);
  align-items: start;
}
.recovery-task-context { padding: 18px 22px; margin-bottom: 20px; border-left: 3px solid var(--accent); }
.recovery-task-context p { color: var(--muted); margin: 6px 0; }
.task-fields { display: grid; gap: 24px; padding: var(--gutter); }
.task-fields > *, .field-row > *, .task-guide, .process li > div { min-width: 0; }
.field-row { display: grid; gap: 16px; grid-template-columns: minmax(190px, 2fr) minmax(0, 3fr); }
.upload-mode { grid-template-columns: minmax(0, 1fr); }
.task-fields label { margin-bottom: 8px; }
.task-fields :is(input, select) { height: 44px; min-height: 44px; padding: 8px 12px; }
.label-row { margin: 0 0 8px; flex-wrap: wrap; gap: 6px; }
.label-row label { margin: 0; }
.label-row button { display: inline-flex; align-items: center; gap: 5px; font-size: 13px; }
#description { line-height: 1.8; min-height: 160px; }
.field-hint, .form-footer > span { font-size: 13px; }
#description-hint { display: flex; justify-content: space-between; gap: 4px 12px; flex-wrap: wrap; }
#description-hint span + span { margin-left: auto; font-variant-numeric: tabular-nums; }
.execution-fields { border-top: 1px solid var(--line); padding-top: 21px; }
.execution-fields .field-row { grid-template-columns: minmax(0, 3fr) minmax(150px, 2fr); }
.execution-fields .with-scenario { grid-template-columns: minmax(150px, 1fr) minmax(150px, .9fr) minmax(190px, 1.25fr); }
.execution-fields label span { margin-left: 4px; font-size: 12px; color: var(--muted); font-weight: 400; }
.form-footer { padding: 18px var(--gutter); }
.form-footer .button { min-width: 136px; min-height: 44px; }

.task-guide { display: grid; gap: 26px; overflow-wrap: anywhere; }
.task-guide h2 { display: flex; align-items: center; gap: 9px; font-size: 16px; }
.task-guide h2 svg { color: var(--accent); }
.task-guide h3 { font-size: 14px; }
.task-guide p { color: var(--muted); font-size: 13px; line-height: 1.75; margin-top: 5px; }
.project-summary { padding: 22px 24px; }
.project-summary > h3 { margin-top: 18px; font-size: 16px; color: var(--accent); }
.project-summary dl { display: grid; gap: 8px; font-size: 13px; margin: 14px 0 0; }
.project-summary dl div { display: grid; grid-template-columns: 4em minmax(0, 1fr); gap: 14px; }
.project-summary dt { color: var(--muted); }
.project-summary dd { margin: 0; }
.project-summary .runner-list { margin: 18px 0; }
.project-summary .runner-list div { display: flex; justify-content: space-between; }
.runner-list dt { color: var(--ink); font-weight: 600; }
.runner-list dd { color: var(--muted); }
.example-block { margin-top: 18px; padding-top: 16px; border-top: 1px solid var(--line); }
.example-block p { white-space: pre-wrap; max-height: 12em; overflow: auto; }
.process { padding: 0 12px; }
.process ol { display: grid; gap: 20px; padding: 0; margin: 20px 0 0; list-style: none; }
.process li { position: relative; display: flex; gap: 14px; }
.process li > svg {
  flex: none;
  width: 32px;
  height: 32px;
  padding: 7px;
  background: var(--accent-soft);
  color: var(--accent);
  border-radius: 50%;
}
.process li:not(:last-child)::after {
  content: '';
  position: absolute;
  left: 16px;
  top: 38px;
  bottom: -14px;
  border-left: 1px solid var(--line);
}
@media (max-width: 1200px) {
  .execution-fields .with-scenario { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .scenario-field { grid-column: 1 / -1; }
}
@media (max-width: 900px) {
  .composer { grid-template-columns: minmax(0, 1fr); }
  .task-guide { grid-template-columns: repeat(2, minmax(0, 1fr)); align-items: start; }
  .process { padding: 6px 0; }
}
@media (max-width: 640px) {
  .composer { --gutter: 18px; }
  .task-guide { grid-template-columns: minmax(0, 1fr); gap: 18px; }
  .task-fields { gap: 20px; }
  .task-fields :is(input, select, textarea) { font-size: 16px; }
  .project-summary { padding: var(--gutter); }
}
@media (max-width: 520px) {
  .field-row, .execution-fields .field-row { grid-template-columns: minmax(0, 1fr); }
  .form-footer { flex-direction: column-reverse; gap: 12px; }
  .form-footer > span { max-width: none; }
  .form-footer .button { width: 100%; }
}
</style>
