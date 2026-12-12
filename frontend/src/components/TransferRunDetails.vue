<script setup lang="ts">
import { computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { experiment } from '../features/transferExperiment'

type Trial = typeof experiment.trials[number]
const props = defineProps<{ run: Trial }>()
defineEmits<{ overview: [] }>()
const reference = computed(() => experiment.cases.find(item => item.id === props.run.caseId)
  ?.references.find(item => item.id === props.run.referenceId))
const number = (value: number | null) => value == null ? '未记录' : value.toLocaleString('zh-CN')
const outcomeLabel: Record<string, string> = { passed: '通过', failed: '失败', skipped: '跳过', error: '错误' }
const patchClass = (line: string) => line.startsWith('+++') || line.startsWith('---') ? 'patch-file' : line.startsWith('+') ? 'patch-add' : line.startsWith('-') ? 'patch-remove' : line.startsWith('@@') ? 'patch-location' : ''
</script>

<template>
  <section class="transfer-run-detail" data-testid="transfer-run-detail" aria-label="本次运行的验证与修改证据">
    <div class="transfer-detail-heading"><h3>本次运行证据</h3><code>{{ run.id }}</code></div>
    <dl class="transfer-check-summary"><div><dt>目标测试</dt><dd>{{ run.tests.targetPassed }} / {{ run.tests.targetTotal }} 通过</dd></div><div><dt>回归测试</dt><dd>{{ run.tests.regressionPassed }} / {{ run.tests.regressionTotal }} 通过</dd></div><div><dt>修复后经验提取</dt><dd>{{ number(run.extractionTokens) }} token</dd></div></dl>
    <details v-if="run.referenceId" class="transfer-reference-receipt">
      <summary>
        <AppIcon name="book" :size="17" />
        <span>参考经验</span>
        <strong>{{ reference?.title ?? '未记录标题' }}</strong>
        <AppIcon name="chevron-down" :size="16" />
      </summary>
      <div class="reference-body">
        <p v-if="reference">{{ reference.solution }}</p>
        <p>{{ run.injectedRequests }} 次决策请求包含这条经验，引用校验{{ run.referenceVerified ? '有效' : '未通过' }}。</p>
        <p>经验 ID <code>{{ run.referenceId }}</code></p>
      </div>
    </details>
    <p v-else class="transfer-integrity">无经验组，未提供历史经验。引用校验{{ run.referenceVerified ? '有效' : '未通过' }}。</p>
    <p class="transfer-integrity">原始目标源码{{ run.checks.originalUnchanged ? '未改变' : '存在变化' }}，受保护的测试与配置{{ run.checks.protectedUnchanged ? '未改变' : '存在变化' }}。以下为修复后的独立终验。</p>
    <details class="transfer-test-list">
      <summary>
        <AppIcon name="shield" :size="17" />
        <span>逐项测试结果</span><strong>{{ run.testCases.length }} 项</strong>
        <AppIcon name="chevron-down" :size="16" />
      </summary>
      <ul tabindex="0" aria-label="逐项测试结果，可滚动查看"><li v-for="test in run.testCases" :key="`${test.category}-${test.name}`" data-testid="transfer-test-case"><span class="transfer-test-outcome" :class="{ 'transfer-test-not-passed': test.outcome !== 'passed' }">{{ outcomeLabel[test.outcome] ?? test.outcome }}</span><span class="transfer-test-category">{{ test.category === 'target' ? '目标' : '回归' }}</span><code>{{ test.name }}</code></li></ul>
    </details>
    <div class="transfer-patch"><div class="transfer-patch-heading"><h4>实际代码修改</h4><span>{{ run.changedFiles.length }} 个文件</span></div><p>{{ run.changedFiles.join('、') }}</p><pre tabindex="0" aria-label="本次运行的实际代码差异，可横向滚动" data-testid="transfer-run-diff"><code><span v-for="(line, index) in run.patch.split('\n')" :key="index" :class="patchClass(line)">{{ line }}{{ '\n' }}</span></code></pre></div>
    <div class="transfer-detail-limit">
      <p>补丁与测试记录能说明改了什么，无法证明模型是否采纳了所提供的经验。</p>
      <button type="button" class="transfer-overview-return text-button" @click="$emit('overview')">
        <AppIcon name="arrow" :size="16" />返回结果概览
      </button>
    </div>
  </section>
</template>

<style scoped>
.transfer-run-detail { min-width: 0; padding: 28px; background: var(--surface-soft); font-size: 14px; line-height: 1.8; }
.transfer-detail-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px; }
.transfer-detail-heading h3 { font-size: 16px; }
.transfer-detail-heading code { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }
.transfer-check-summary { display: flex; flex-wrap: wrap; gap: 12px 40px; margin: 18px 0; }
.transfer-check-summary dt { color: var(--muted); font-size: 12px; }
.transfer-check-summary dd { margin: 8px 0 0; font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; }
.transfer-reference-receipt,.transfer-integrity,.transfer-test-list { font-size: 13px; line-height: 1.85; overflow-wrap: anywhere; margin: 12px 0; }
.transfer-integrity { color: var(--muted); }
details { background: var(--surface); border: 1px solid var(--line); border-radius: 10px; }
summary { display: flex; align-items: center; gap: 10px; min-height: 46px; padding: 8px 14px; }
summary::-webkit-details-marker { display: none; }
summary span { white-space: nowrap; color: var(--muted); }
summary svg, summary:hover { color: var(--accent); }
summary svg:last-child { margin-left: auto; }
details[open] summary svg:last-child { transform: rotate(180deg); }
.reference-body { border-top: 1px solid var(--line); padding: 14px 16px; }
.reference-body p + p { margin-top: 4px; color: var(--muted); }
.transfer-patch h4 { margin: 0; font-size: 14px; font-weight: 600; }
.transfer-test-list ul { display: grid; gap: 6px; max-height: 320px; overflow: auto; list-style: none; padding: 12px 16px; margin: 0; border-top: 1px solid var(--line); }
.transfer-test-list li { display: grid; grid-template-columns: 32px 32px minmax(0,1fr); gap: 12px; align-items: start; padding: 7px 0; font-size: 12px; }
.transfer-test-outcome { color: var(--success); }
.transfer-test-not-passed { color: var(--danger); }
.transfer-test-category { color: var(--muted); }
.transfer-test-list code { font-size: 12px; overflow-wrap: anywhere; }
.transfer-patch { min-width: 0; overflow: hidden; border: 1px solid var(--code-line); border-radius: 8px; background: var(--code-bg); color: var(--code-ink); }
.transfer-patch-heading { display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 20px 8px; }
.transfer-patch-heading > span,.transfer-patch > p { color: var(--code-muted); font-size: 12px; }
.transfer-patch > p { overflow-wrap: anywhere; padding: 0 20px 16px; border-bottom: 1px solid var(--code-line); }
.transfer-patch pre { max-height: 440px; overflow: auto; padding: 20px; margin: 0; font-size: 12px; line-height: 1.85; tab-size: 4; }
.patch-add { color: #9cddb8; }
.patch-remove { color: #ffb3b9; }
.patch-file { color: var(--code-ink); font-weight: 600; }
.patch-location { color: #9ddbe6; }
.transfer-detail-limit { display: flex; justify-content: space-between; gap: 8px 16px; align-items: center; flex-wrap: wrap; color: var(--muted); font-size: 12px; margin-top: 12px; }
.transfer-overview-return { display: inline-flex; align-items: center; gap: 6px; min-height: 40px; font-size: 13px; }
.transfer-overview-return svg { transform: rotate(180deg); }
@media (max-width: 680px) {
  .transfer-run-detail { padding: 24px 12px; }
  .transfer-check-summary { gap: 10px 24px; margin: 16px 0; }
  .transfer-check-summary dd { margin-top: 1px; font-size: 14px; }
  summary { gap: 7px; padding-inline: 10px; }
  .transfer-reference-receipt summary { display: grid; grid-template-columns: auto 1fr auto; gap: 2px 8px; }
  .transfer-reference-receipt summary strong { grid-area: 2 / 2 / 3 / 4; }
  .transfer-test-list ul { padding: 12px 8px; }
  .transfer-test-list li { grid-template-columns: 28px 28px minmax(0,1fr); gap: 6px; }
  .transfer-patch-heading { flex-wrap: wrap; padding: 16px 12px 8px; gap: 8px; }
  .transfer-patch > p { padding-inline: 12px; }
  .transfer-patch pre { padding: 16px 12px; }
}
</style>
