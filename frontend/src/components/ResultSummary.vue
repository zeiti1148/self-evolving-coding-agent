<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import type { AgentResult } from '../api/contracts'
import { testCounts } from '../features/testPresentation'
import AppIcon from './AppIcon.vue'
import ExperienceRetry from './ExperienceRetry.vue'
const emit = defineEmits<{ updated: [] }>()
const props = defineProps<{ result: AgentResult; testSourceAvailable?: boolean; codeDiffAvailable?: boolean }>()
const verificationCounts = computed(() => {
  const final = props.result.tool_results.at(-1)
  return final?.metadata.final_verification === true ? testCounts(final) : null
})
const verifiedRepair = computed(() => props.result.tests_passed === true
  && props.result.status === 'succeeded' && props.result.repair_succeeded)
const conclusion = computed(() => {
  const result = props.result
  if (result.tests_passed === true) return verifiedRepair.value
    ? '程序最终测试已通过，修复成功。' : '最终测试已通过，但任务流程尚未完成。'
  if (result.tests_passed === false) return '程序最终测试未通过，修复尚未完成。'
  return '任务未完成验证，暂不能确认修复成功。'
})
</script>
<template>
  <section class="panel result-panel" aria-labelledby="result-title">
    <div class="panel-heading">
      <span class="section-icon" :class="verifiedRepair ? 'verified' : result.tests_passed === false ? 'failed' : 'incomplete'">
        <AppIcon :name="verifiedRepair ? 'check' : 'warning'" />
      </span>
      <div>
        <h2 id="result-title">最终结果</h2>
        <p class="result-summary">{{ conclusion }}</p>
      </div>
    </div>
    <div class="result-body">
      <div class="fact-grid">
        <div><span>代码修复</span><strong :class="result.repair_succeeded ? 'text-success' : 'text-muted'">{{ result.repair_succeeded ? '修复成功' : '未确认修复成功' }}</strong></div>
        <div><span>最终测试</span><strong :class="result.tests_passed === true ? 'text-success' : result.tests_passed === false ? 'text-danger' : 'text-muted'">{{ result.tests_passed === true ? '测试通过' : result.tests_passed === false ? '测试未通过' : '未完成验证' }}</strong></div>
        <div><span>经验记录</span><strong :class="result.experience_saved === true ? 'text-success' : result.experience_saved === false ? 'text-warning' : 'text-muted'">{{ result.experience_saved === true ? '已保存经验' : result.experience_saved === false ? '保存失败' : '未尝试保存' }}</strong></div>
      </div>
      <p v-if="verificationCounts" class="verification-counts">
        <span>最终验证：共 {{ verificationCounts.tests }} 项测试</span>
        <span :class="{ 'text-danger': verificationCounts.failures }">失败 {{ verificationCounts.failures }} 项</span>
        <span :class="{ 'text-danger': verificationCounts.errors }">异常 {{ verificationCounts.errors }} 项</span>
        <span :class="{ 'text-warning': verificationCounts.skipped }">跳过 {{ verificationCounts.skipped }} 项</span>
      </p>
      <p v-if="result.error_message" class="error-notice">{{ result.error_message }}</p>
      <p v-if="result.experience_save_error" class="warning-notice">{{ result.experience_save_error }}</p>
      <ExperienceRetry v-if="result.repair_succeeded && result.tests_passed === true && result.experience_saved !== true && result.changed_files.length && verificationCounts" :task-id="result.task_id" @updated="emit('updated')" />
      <div v-if="testSourceAvailable || codeDiffAvailable" class="result-links">
        <RouterLink v-if="testSourceAvailable" :to="`/tasks/${result.task_id}/tests`" class="source-entry-link">
          <AppIcon name="code" :size="17" />查看测试源码
        </RouterLink>
        <RouterLink v-if="codeDiffAvailable" :to="`/tasks/${result.task_id}/changes`" class="source-entry-link">
          <AppIcon name="file" :size="17" />查看修复前后对比
        </RouterLink>
      </div>
      <slot name="evidence" />
      <div class="changed-files"><h3>修改的文件 <span class="count-chip">{{ result.changed_files.length }}</span></h3><ul v-if="result.changed_files.length"><li v-for="file in result.changed_files" :key="file"><AppIcon name="file" :size="17" /><RouterLink v-if="codeDiffAvailable && /\.(java|py|go|c|cc|cpp|cxx|h|hpp|hxx)$/i.test(file)" :to="{ path: `/tasks/${result.task_id}/changes`, query: { file } }" :aria-label="`查看 ${file} 的代码对比`"><code>{{ file }}</code></RouterLink><code v-else>{{ file }}</code></li></ul><p v-else class="text-muted">没有记录文件修改。</p></div>
      <div v-if="result.experience_saved" class="saved-experience"><div><AppIcon name="book" /><span>这次修复已进入经验库，后台会自动比较已有经验。</span></div><ul class="experience-links"><li v-for="(id, index) in (result.experience_ids ?? (result.experience_id ? [result.experience_id] : []))" :key="id"><RouterLink :to="{ path: '/experiences', query: { id } }">查看经验 {{ index + 1 }} 的合并与冲突处理结果 <code>{{ id }}</code></RouterLink></li></ul></div>
      <details class="process-summary">
        <summary>过程摘要（供参考）<AppIcon class="disclosure-chevron" name="chevron-down" :size="16" /></summary>
        <p class="field-hint">过程摘要可能早于最终测试，最终结论以上方验证结果为准。</p>
        <p>{{ result.summary }}</p>
      </details>
    </div>
  </section>
</template>

<style scoped>
.section-icon.verified { background: var(--success-bg); color: var(--success); }
.section-icon.failed { background: var(--danger-bg); color: var(--danger); }
.section-icon.incomplete { background: var(--warning-bg); color: var(--warning); }
.result-summary { margin: 4px 0 0; font-size: 14px; line-height: 1.6; color: var(--muted); }
.result-body { padding: 24px 24px 12px; }
.fact-grid { margin: 0; border-radius: 12px; }
.fact-grid > div { padding: 16px 20px; gap: 8px; }
.fact-grid span { font-size: 13px; }
.verification-counts, .result-links { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 20px; }
.verification-counts { margin: 16px 0 0; color: var(--muted); font-size: 14px; font-variant-numeric: tabular-nums; }
.result-links { margin-top: 12px; }
.source-entry-link { min-height: 36px; font-size: 14px; }
.changed-files { margin-top: 20px; }
.changed-files li { align-items: center; font-size: 13px; border-radius: 8px; }
.changed-files li + li { margin-top: 6px; }
.saved-experience { flex-wrap: wrap; gap: 12px; margin-top: 20px; padding-top: 20px; }
.saved-experience > div { font-size: 14px; }
.experience-links { margin: 0; min-width: 0; font-size: 14px; }
.experience-links code { display: block; font-size: 12px; color: var(--muted); }
.process-summary { margin: 20px 0 0; border-top: 1px solid var(--line); font-size: 14px; }
.process-summary > summary {
  min-height: 48px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--ink);
  font-weight: 500;
}
.process-summary > summary:hover { color: var(--accent); }
.process-summary > p { margin: 0 0 12px; line-height: 1.75; }
@media (max-width: 680px) {
  .result-body { padding: 16px 16px 8px; }
  .fact-grid > div { padding: 12px; align-items: center; }
  .fact-grid strong { font-size: 15px; }
  .verification-counts, .result-links { column-gap: 12px; }
  .verification-counts span:first-child { flex-basis: 100%; }
  .source-entry-link { min-height: 40px; }
}
</style>
