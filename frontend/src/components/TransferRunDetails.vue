<script setup lang="ts">
import { experiment } from '../features/transferExperiment'

type Trial = typeof experiment.trials[number]
defineProps<{ run: Trial }>()
const number = (value: number | null) => value == null ? '未记录' : value.toLocaleString('zh-CN')
const outcomeLabel: Record<string, string> = { passed: '通过', failed: '失败', skipped: '跳过', error: '错误' }
const patchClass = (line: string) => line.startsWith('+++') || line.startsWith('---') ? 'patch-file' : line.startsWith('+') ? 'patch-add' : line.startsWith('-') ? 'patch-remove' : line.startsWith('@@') ? 'patch-location' : ''
</script>

<template>
  <section class="transfer-run-detail" data-testid="transfer-run-detail" aria-label="本次运行的验证与修改证据">
    <div class="transfer-detail-heading"><h3>本次运行证据</h3><code>{{ run.id }}</code></div>
    <dl class="transfer-check-summary"><div><dt>目标测试</dt><dd>{{ run.tests.targetPassed }} / {{ run.tests.targetTotal }} 通过</dd></div><div><dt>回归测试</dt><dd>{{ run.tests.regressionPassed }} / {{ run.tests.regressionTotal }} 通过</dd></div><div><dt>修复后经验提取</dt><dd>{{ number(run.extractionTokens) }} token</dd></div></dl>
    <p class="transfer-reference-receipt">{{ run.referenceId ? `实际参考 ${run.referenceId}；${run.injectedRequests} 次决策请求注入。` : '无经验组：没有提供历史经验。' }} 引用校验{{ run.referenceVerified ? '有效' : '未通过' }}。</p>
    <p class="transfer-integrity">原始目标源码{{ run.checks.originalUnchanged ? '未改变' : '存在变化' }}；运行中受保护的测试与配置{{ run.checks.protectedUnchanged ? '未改变' : '存在变化' }}。以下为修复后的独立终验。</p>
    <div class="transfer-test-list"><h4>逐项测试结果</h4><ul tabindex="0" aria-label="逐项测试结果，可滚动查看"><li v-for="test in run.testCases" :key="`${test.category}-${test.name}`" data-testid="transfer-test-case"><span class="transfer-test-outcome" :class="{ 'transfer-test-not-passed': test.outcome !== 'passed' }">{{ outcomeLabel[test.outcome] ?? test.outcome }}</span><span class="transfer-test-category">{{ test.category === 'target' ? '目标' : '回归' }}</span><code>{{ test.name }}</code></li></ul></div>
    <div class="transfer-patch"><div class="transfer-patch-heading"><h4>实际代码修改</h4><span>{{ run.changedFiles.length }} 个文件</span></div><p>{{ run.changedFiles.join('、') }}</p><pre tabindex="0" aria-label="本次运行的实际代码差异，可横向滚动" data-testid="transfer-run-diff"><code><span v-for="(line, index) in run.patch.split('\n')" :key="index" :class="patchClass(line)">{{ line }}{{ '\n' }}</span></code></pre></div>
    <p class="transfer-detail-limit">这里展示实际补丁与测试回执，不包含完整模型决策文本；不能据此断言模型明确引用或忽略了经验。</p>
  </section>
</template>

<style scoped>
.transfer-run-detail { min-width: 0; padding: 28px; background: var(--surface-soft); font-size: 14px; line-height: 1.8; }
.transfer-detail-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px 24px; }
.transfer-detail-heading h3 { font-size: 16px; }
.transfer-detail-heading code { color: var(--muted); font-size: 12px; overflow-wrap: anywhere; }
.transfer-check-summary { display: flex; flex-wrap: wrap; gap: 24px 40px; margin: 28px 0; }
.transfer-check-summary dt { color: var(--muted); font-size: 12px; }
.transfer-check-summary dd { margin: 8px 0 0; font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; }
.transfer-reference-receipt,.transfer-integrity { color: var(--muted); font-size: 13px; line-height: 1.9; overflow-wrap: anywhere; margin: 12px 0; }
.transfer-test-list { margin: 28px 0; }
.transfer-test-list h4,.transfer-patch h4 { margin: 0; font-size: 14px; font-weight: 600; }
.transfer-test-list ul { display: grid; gap: 6px; max-height: 320px; overflow: auto; overscroll-behavior: contain; list-style: none; padding: 12px 16px; margin: 16px 0 0; background: var(--surface); border: 1px solid var(--line); border-radius: 6px; }
.transfer-test-list li { display: grid; grid-template-columns: 32px 32px minmax(0,1fr); gap: 12px; align-items: start; padding: 7px 0; font-size: 12px; }
.transfer-test-outcome { color: var(--success); }
.transfer-test-not-passed { color: var(--danger); }
.transfer-test-category { color: var(--muted); }
.transfer-test-list code { font-size: 12px; overflow-wrap: anywhere; }
.transfer-patch { min-width: 0; overflow: hidden; border: 1px solid var(--code-line); border-radius: 8px; background: var(--code-bg); color: var(--code-ink); }
.transfer-patch-heading { display: flex; justify-content: space-between; align-items: baseline; gap: 16px; padding: 20px 20px 8px; }
.transfer-patch-heading > span,.transfer-patch > p { color: var(--code-muted); font-size: 12px; }
.transfer-patch > p { overflow-wrap: anywhere; padding: 0 20px 16px; border-bottom: 1px solid var(--code-line); }
.transfer-patch pre { max-height: 440px; overflow: auto; overscroll-behavior: contain; padding: 20px; margin: 0; font-size: 12px; line-height: 1.85; tab-size: 4; }
.patch-add { color: #9cddb8; }
.patch-remove { color: #ffb3b9; }
.patch-file { color: var(--code-ink); font-weight: 600; }
.patch-location { color: #9ddbe6; }
.transfer-detail-limit { color: var(--muted); font-size: 12px; line-height: 1.9; margin-top: 20px; }
@media (max-width: 680px) {
  .transfer-run-detail { padding: 24px 12px; }
  .transfer-check-summary { gap: 20px 28px; margin: 24px 0; }
  .transfer-test-list ul { padding: 12px 8px; }
  .transfer-test-list li { grid-template-columns: 28px 28px minmax(0,1fr); gap: 6px; }
  .transfer-patch-heading { flex-wrap: wrap; padding: 16px 12px 8px; gap: 8px; }
  .transfer-patch > p { padding-inline: 12px; }
  .transfer-patch pre { padding: 16px 12px; }
}
</style>
