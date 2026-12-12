<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, useId } from 'vue'
import { useApiContext } from '../api/context'
import type { RegisteredProject, RunnerConfig } from '../api/contracts'
import AppIcon from './AppIcon.vue'
defineProps<{ title?: string }>()
const emit = defineEmits<{ ready: [project: RegisteredProject | null] }>()
const { api, mock } = useApiContext()
const uid = useId(), label = ref(''), root = ref(''), file = ref<File>(), error = ref(''), busy = ref(false)
const project = ref<RegisteredProject>(), runtimes = ref<string[]>([]), python = ref('')
const targets = ref(''), paths = ref('.\nsrc'), plugins = ref(''), deselect = ref(''), seconds = ref(300), dirty = ref(false)
const controller = new AbortController()
onMounted(async () => { try { runtimes.value = (await api.runtimeOptions?.(controller.signal))?.python ?? [] } catch { /* Upload remains available. */ } })
onBeforeUnmount(() => controller.abort())
function changed() { dirty.value = true; emit('ready', null) }
function resetImport() {
  project.value = undefined
  error.value = ''
  emit('ready', null)
}
function selectFile(event: Event) {
  file.value = (event.target as HTMLInputElement).files?.[0]
  resetImport()
}
const lines = (text: string) => text.split('\n').map(s => s.trim()).filter(Boolean)
async function upload() {
  if (!file.value || busy.value || !api.uploadProject) return
  if (file.value.size > 64 * 1024 * 1024) { error.value = 'ZIP 文件最多 64 MiB。'; return }
  busy.value = true; error.value = ''; emit('ready', null)
  try {
    project.value = await api.uploadProject(file.value, label.value || file.value.name.replace(/\.zip$/i, ''), root.value, controller.signal)
    const config = project.value.runner_config
    if (config) { python.value = config.python_executable || ''; paths.value = config.python_paths.join('\n'); targets.value = config.test_targets.join('\n'); deselect.value = config.deselect.join('\n'); plugins.value = config.pytest_plugins.join('\n'); seconds.value = config.timeout_seconds }
    dirty.value = !!config?.python_version && !config.python_executable
    emit('ready', dirty.value ? null : project.value)
  } catch (cause) { if (!controller.signal.aborted) error.value = cause instanceof Error ? cause.message : '上传失败' }
  finally { busy.value = false }
}
async function configure() {
  if (!project.value || !api.configureProject || busy.value) return
  busy.value = true; error.value = ''
  const config: RunnerConfig = { ...project.value.runner_config, python_executable: python.value || null, python_paths: lines(paths.value), test_targets: lines(targets.value),
    deselect: lines(deselect.value), pytest_plugins: lines(plugins.value), timeout_seconds: Number(seconds.value) }
  try {
    project.value = await api.configureProject(project.value.id, config, controller.signal)
    dirty.value = false; emit('ready', project.value)
  } catch (cause) { if (!controller.signal.aborted) error.value = cause instanceof Error ? cause.message : '保存配置失败' }
  finally { busy.value = false }
}
</script>
<template>
  <section class="import-project" :aria-label="title || '上传项目'">
    <h3 v-if="title">{{ title }}</h3>
    <div class="file-row">
      <label class="file-picker" :for="uid + '-file'" :class="{ disabled: busy || mock }">
        <AppIcon name="file" :size="22" />
        <span>
          <strong :title="file?.name">{{ file?.name || '选择项目 ZIP 文件' }}</strong>
          <small>{{ file ? '点击更换文件' : '支持 ZIP 压缩包，最大 64 MiB' }}</small>
        </span>
        <input :id="uid + '-file'" type="file" accept=".zip,application/zip" aria-label="项目压缩包"
          :disabled="busy || mock" @change="selectFile" />
      </label>
      <button type="button" class="button secondary" :disabled="!file || busy || mock" @click="upload">
        {{ busy ? '正在处理…' : '导入项目' }}
      </button>
    </div>
    <details class="import-options">
      <summary><AppIcon name="chevron-down" class="disclosure-chevron" :size="15" />自定义项目名称和子目录</summary>
      <div>
        <div>
          <label :for="uid + '-name'">项目名称</label>
          <input :id="uid + '-name'" v-model="label" placeholder="使用文件名" :disabled="busy" @input="resetImport" />
        </div>
        <div>
          <label :for="uid + '-root'">项目子目录（可选）</label>
          <input :id="uid + '-root'" v-model="root" placeholder="自动识别 ZIP 根目录" :disabled="busy" @input="resetImport" />
        </div>
      </div>
    </details>
    <p v-if="mock" class="warning-notice">上传和真实实验需要后端连接模式。</p>
    <div v-if="project" class="import-receipt" :class="{ pending: dirty }" role="status">
      <strong>
        <AppIcon :name="dirty ? 'warning' : 'check'" :size="17" />
        {{ project.label }} · {{ ({java:'Java', python:'Python', go:'Go', cpp:'C++'})[project.language] }}
      </strong>
      <span>{{ project.file_count ? project.file_count + ' 个文件 · ' : '' }}{{ dirty ? '请保存测试配置后再提交' : '已导入，可提交任务' }}</span>
      <small v-if="project.source_digest">源码指纹 {{ project.source_digest.slice(0, 16) }}</small>
      <small v-if="project.runner_config?.python_version">
        要求 Python {{ project.runner_config.python_version }} · {{ project.runner_config.python_executable ? '已选择运行环境，可展开查看解释器与测试范围' : '未找到完全匹配的环境，请在下方选择已安装所需依赖的解释器' }}
      </small>
    </div>
    <details v-if="project" class="runner-config" :open="dirty">
      <summary><AppIcon name="chevron-down" class="disclosure-chevron" :size="15" />测试与运行环境设置</summary>
      <fieldset :disabled="busy">
        <p class="field-hint">
          {{ ({ python: '使用已安装项目依赖的 Python 解释器。', go: '使用 go test ./... 运行测试。', cpp: '使用 CMake 构建项目，通过 CTest 运行测试。', java: '使用 Maven 运行项目测试。' })[project.language] }}
          缺少依赖或编译器时会显示实际错误。
        </p>
        <template v-if="project.language === 'python'">
          <label :for="uid + '-python'">Python 解释器</label><select :id="uid + '-python'" v-model="python" @change="changed"><option value="">后端默认环境</option><option v-for="path in runtimes" :key="path" :value="path">{{ path }}</option></select>
          <label :for="uid + '-custom-python'">或指定解释器完整路径</label><input :id="uid + '-custom-python'" v-model="python" placeholder="D:/my-project/.venv/Scripts/python.exe" @input="changed" />
          <label :for="uid + '-targets'">验收测试路径（每行一项，留空执行全部测试）</label><textarea :id="uid + '-targets'" v-model="targets" rows="3" placeholder="tests/test_feature.py" @input="changed" />
          <label :for="uid + '-paths'">源码导入目录（每行一项）</label><textarea :id="uid + '-paths'" v-model="paths" rows="2" @input="changed" />
          <label :for="uid + '-plugins'">额外 pytest 插件（每行一项）</label><textarea :id="uid + '-plugins'" v-model="plugins" rows="2" placeholder="pytester" @input="changed" />
          <label :for="uid + '-deselect'">明确排除的测试节点（计入实验配置，不算通过）</label><textarea :id="uid + '-deselect'" v-model="deselect" rows="2" placeholder="tests/test_optional.py::test_external_dependency" @input="changed" />
        </template>
        <label :for="uid + '-seconds'">单轮测试最长秒数</label><input :id="uid + '-seconds'" v-model="seconds" type="number" min="10" max="900" @input="changed" />
        <button class="button secondary" type="button" :disabled="busy || !dirty" @click="configure">保存测试配置</button>
      </fieldset>
    </details>
    <p v-if="error" role="alert" class="error-notice">{{ error }}</p>
  </section>
</template>

<style scoped>
.import-project { margin-top: 14px; }
.file-row { display: flex; align-items: center; gap: 14px; }
.file-picker {
  position: relative;
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
  margin: 0;
  padding: 13px 16px;
  border: 1px dashed var(--accent-border);
  border-radius: 10px;
  color: var(--accent);
  background: var(--surface-soft);
}
.file-picker:not(.disabled):hover { background: var(--accent-soft); border-color: var(--accent); }
.file-picker:focus-within { outline: 2px solid var(--focus); outline-offset: 2px; }
.file-picker input { position: absolute; inset: 0; height: 100%; width: 100%; opacity: 0; cursor: pointer; }
.file-picker.disabled { color: var(--muted); }
.file-picker.disabled input { cursor: not-allowed; }
.file-picker span, .import-options > div > div { min-width: 0; }
.file-picker strong { display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-weight: 600; }
.file-picker small, .import-receipt small { font-size: 12px; color: var(--muted); font-weight: 400; }
.file-picker svg, .import-receipt svg { flex: none; }
.import-project summary {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 32px;
  color: var(--muted);
  font-size: 13px;
}
.import-project summary:hover { color: var(--accent); }
.import-options { margin-top: 6px; }
.import-options > div { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 10px; }
.import-receipt {
  display: grid;
  gap: 4px;
  margin: 12px 0 6px;
  padding: 14px 16px;
  background: var(--success-bg);
  color: var(--success);
  border-radius: 8px;
  font-size: 13px;
  overflow-wrap: anywhere;
}
.import-receipt strong { display: flex; align-items: center; gap: 6px; }
.import-receipt.pending { color: var(--warning); background: var(--warning-bg); }
.runner-config fieldset { min-width: 0; margin: 0; padding: 0; border: 0; }
.runner-config label { margin: 14px 0 6px; }
.runner-config textarea { min-height: 72px; line-height: 1.6; }
.runner-config .button { margin-top: 14px; }
@media (max-width: 640px) {
  .import-project :is(input, textarea, select) { font-size: 16px; }
  .import-options > div { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 520px) {
  .file-row { display: grid; grid-template-columns: minmax(0, 1fr); gap: 10px; }
  .file-picker { padding: 12px; gap: 8px; }
}
</style>
