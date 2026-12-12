<script setup lang="ts">
import AppIcon from './AppIcon.vue'
import { conditions, experiment, type TransferTrial } from '../features/transferExperiment'

defineProps<{ caseLabel: (id: string) => string }>()
defineEmits<{ inspect: [run: TransferTrial] }>()

const grid = conditions.map(condition => ({
  ...condition,
  cases: experiment.cases.map(item => ({
    id: item.id,
    runs: experiment.trials.filter(run => run.caseId === item.id && run.condition === condition.id)
      .sort((a, b) => a.repetition - b.repetition),
  })),
}))
function description(label: string, condition: string, run: TransferTrial) {
  return [label, condition, '第 ' + run.repetition + ' 次', run.outcome === 'passed' ? '通过' : '未通过', '查看证据'].join('，')
}
</script>

<template>
  <section class="outcome" aria-labelledby="transfer-conclusion">
    <div class="outcome-copy">
      <div class="batch"><AppIcon name="experiment" :size="17" /> 2026-12-01 批次 </div>
      <h2 id="transfer-conclusion">本轮未观察到修复成功率提升</h2>
      <p>三组都修好了两个新 bug。无经验组的成功率已达 100%，这批任务无法区分经验带来的提升。加入经验后，修复所用的 token 也没有稳定减少。</p>
      <ul aria-label="实验规模">
        <li><b>{{ experiment.study.independentTasks }}</b> 个独立 bug</li>
        <li>每组每题 <b>{{ experiment.study.repetitions }}</b> 次</li>
        <li>共 <b>{{ experiment.trials.length }}</b> 次运行</li>
      </ul>
    </div>
    <div class="trial-grid" role="group" aria-label="按任务和经验条件查看单次运行证据">
      <div class="grid-head">运行结果</div>
      <div v-for="item in experiment.cases" :key="item.id" class="grid-head">{{ caseLabel(item.id) }}</div>
      <template v-for="row in grid" :key="row.id">
        <span>{{ row.label }}</span>
        <div v-for="item in row.cases" :key="item.id" class="repeats">
          <button
            v-for="run in item.runs" :id="'outcome-' + run.id" :key="run.id" type="button"
            :class="{ failed: run.outcome !== 'passed' }"
            :aria-label="description(caseLabel(item.id), row.label, run)"
            :title="description(caseLabel(item.id), row.label, run)"
            @click="$emit('inspect', run)"
          >
            <AppIcon :name="run.outcome === 'passed' ? 'check' : 'warning'" :size="17" />
          </button>
        </div>
      </template>
      <small>每格代表一次运行，点击查看测试与补丁</small>
    </div>
  </section>
</template>

<style scoped>
.outcome {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(360px, 36%);
  gap: clamp(28px, 5vw, 72px);
  align-items: center;
  background: linear-gradient(110deg, var(--accent-soft), color-mix(in srgb, var(--accent-soft) 35%, var(--surface)));
  border: 1px solid color-mix(in srgb, var(--accent-border) 65%, var(--line));
  border-radius: 16px;
  padding: 24px clamp(26px, 3vw, 40px);
}
.batch { display: flex; align-items: center; gap: 7px; color: var(--accent); font-size: 13px; font-weight: 600; }
.outcome h2 { font-size: clamp(20px, 2.1vw, 26px); letter-spacing: -.5px; line-height: 1.45; margin: 9px 0; }
.outcome p { max-width: 39em; color: var(--muted); line-height: 1.85; text-wrap: pretty; }
.outcome ul { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 0; padding: 0; margin: 18px 0 0; list-style: none; font-size: 13px; }
.outcome li { display: inline-flex; align-items: baseline; gap: 4px; line-height: 1.2; }
.outcome li + li::before { content: ''; width: 1px; height: 12px; background: var(--accent-border); margin-inline: 14px 10px; }
.outcome b { font-size: 17px; font-weight: 650; }
.trial-grid {
  display: grid;
  grid-template-columns: auto repeat(2,minmax(0,1fr));
  align-items: center;
  column-gap: clamp(12px, 1.6vw, 24px);
  row-gap: 5px;
  font-size: 13px;
  text-align: center;
}
.trial-grid > span, .grid-head:first-child { text-align: left; }
.grid-head { color: var(--muted); font-size: 12px; }
.repeats { display: flex; gap: 5px; }
.repeats button {
  flex: 1; min-width: 0; height: 32px; padding: 0; display: grid; place-items: center;
  color: var(--success);
  border: 1px solid color-mix(in srgb, var(--success-border) 75%, var(--success));
  background: color-mix(in srgb, var(--success-bg) 92%, var(--success));
  border-radius: 7px;
}
.repeats button.failed { color: var(--danger); background: var(--danger-bg); border-color: var(--danger-border); }
.repeats button:hover, .repeats button:focus-visible { color: var(--on-accent); background: var(--accent); border-color: var(--accent); }
.trial-grid small { grid-column: 1 / -1; color: var(--muted); font-size: 12px; margin-top: 3px; }
@media (max-width: 840px) {
  .outcome { grid-template-columns: minmax(0,1fr); padding: 24px; gap: 18px; }
  .trial-grid { max-width: 460px; width: 100%; justify-self: center; }
  .repeats button { height: 36px; }
}
@media (max-width: 530px) {
  .outcome { padding: 18px 16px; }
  .outcome h2 { font-size: clamp(18px, 5vw, 21px); }
  .outcome ul { margin-top: 12px; font-size: 12px; }
  .outcome b { font-size: 15px; }
  .outcome li + li::before { margin-inline: 9px 5px; }
  .trial-grid { column-gap: 12px; font-size: 12px; }
  .repeats { gap: 4px; }
}
@media (max-width: 365px) {
  .trial-grid { column-gap: 8px; }
  .outcome ul { gap: 4px 10px; }
  .outcome li { gap: 2px; }
  .outcome li + li::before { display: none; }
}
</style>
