<script setup lang="ts">
import { conditions, experiment, groupMetrics } from '../features/transferExperiment'

defineProps<{ groups: ReturnType<typeof groupMetrics> }>()

// A fixed, zero-based axis keeps all three scopes visually comparable.
const means = experiment.cases.flatMap(item => groupMetrics(item.id).map(group => group.meanRepairTokens ?? 0))
const step = Math.max(1, Math.ceil(Math.max(...means) / 4000)) * 1000
const ticks = [0, step, 2 * step, 3 * step, 4 * step]
const max = step * 4
const descriptions = {
  none: '不提供历史经验',
  manual: '助手预先选取一条',
  system: '系统自动排序选取一条',
}
function delta(value: number | null) {
  return value == null ? '未记录' : (value < 0 ? '−' : '+') + Math.abs(value).toFixed(1) + '%'
}
</script>

<template>
  <div class="usage" aria-live="polite">
    <div class="usage-row labels" aria-hidden="true">
      <span>经验条件</span>
      <span>修复成功</span>
      <span>平均修复 token</span>
      <span>相对无经验</span>
    </div>
    <article v-for="group in groups" :key="group.condition" class="usage-row" :class="group.condition" data-testid="transfer-group">
      <div class="usage-label">
        <h3>{{ conditions.find(item => item.id === group.condition)?.label }}</h3>
        <small>{{ descriptions[group.condition] }}</small>
      </div>
      <div class="usage-rate">
        <span class="context">修复成功 </span>
        <strong data-testid="success-denominator">{{ group.passed }} / {{ group.runs }}</strong>
      </div>
      <div class="plot" aria-hidden="true">
        <span v-if="group.meanRepairTokens != null" :style="{ width: group.meanRepairTokens / max * 100 + '%' }"></span>
      </div>
      <div class="usage-amount">
        <span class="context">平均修复 token </span>
        <strong>{{ group.meanRepairTokens?.toLocaleString('zh-CN', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) ?? '未记录' }}</strong>
      </div>
      <div class="usage-delta">
        <span v-if="group.condition === 'none'">基线</span>
        <template v-else>
          <span class="context">相对无经验 </span>
          <b :class="{ lower: (group.repairDeltaPercent ?? 0) < 0 }">{{ delta(group.repairDeltaPercent) }}</b>
        </template>
      </div>
    </article>
    <div class="usage-row axis" aria-hidden="true">
      <div class="usage-ticks"><span v-for="tick in ticks" :key="tick">{{ tick.toLocaleString('zh-CN') }}</span></div>
    </div>
  </div>
</template>

<style scoped>
.usage { font-variant-numeric: tabular-nums; }
.usage-row {
  display: grid;
  align-items: center;
  grid-template-columns: minmax(152px, 19%) 11% 1fr 94px minmax(96px, 11%);
  column-gap: 16px;
}
.labels { color: var(--muted); font-size: 13px; border-bottom: 1px solid var(--line); padding-bottom: 10px; }
.labels span:last-child { grid-column: 5; text-align: right; }
article { min-height: 68px; }
article + article { border-top: 1px solid var(--line); }
.usage-label h3 { font-size: 15px; line-height: 1.55; }
.usage-label small { display: block; color: var(--muted); font-size: 12px; margin-top: 1px; }
.usage-rate strong, .usage-amount strong { font-size: 17px; font-weight: 600; }
.usage-amount, .usage-delta { text-align: right; }
.usage-delta { color: var(--muted); }
.usage-delta b { font-size: 15px; font-weight: 600; color: var(--ink); }
.usage-delta b.lower { color: var(--success); }
.plot {
  display: flex; align-items: center; height: 100%;
  background: linear-gradient(to right, var(--line) 1px, transparent 1px) 0 0 / 25% 100%;
  box-shadow: inset -1px 0 var(--line);
}
.plot span { height: 17px; border-radius: 0 5px 5px 0; background-color: var(--accent); }
.none .plot span { background-color: color-mix(in srgb, var(--muted) 74%, var(--surface)); }
.system .plot span { background-color: color-mix(in srgb, var(--accent) 65%, #39b6d8); }
.usage-ticks { grid-column: 3; display: grid; grid-template-columns: repeat(4, 1fr) 0; color: var(--muted); font-size: 12px; }
.usage-ticks span { width: max-content; transform: translateX(-50%); }
.context { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
@media (max-width: 880px) {
  .usage-row { column-gap: 12px; grid-template-columns: 142px 76px 1fr 80px 80px; }
  .usage-amount strong { font-size: 16px; }
}
@media (max-width: 745px) {
  .usage-row { grid-template-columns: minmax(0, 1fr) auto; gap: 9px; }
  .labels { display: none; }
  article { padding: 14px 0; }
  .usage-row.none { padding-top: 0; }
  .usage-rate { text-align: right; }
  .usage-amount { text-align: left; }
  .plot { grid-area: 2 / 1 / 3 / -1; background: var(--hover); box-shadow: none; border-radius: 4px; }
  .plot span { height: 12px; border-radius: 4px; }
  .usage-ticks { grid-column: 1 / -1; border-top: 1px solid var(--line); padding-top: 4px; font-size: 11px; }
  .usage-ticks span:first-child { transform: none; }
  .usage-ticks span:last-child { transform: translateX(-100%); }
  .context { position: static; width: auto; height: auto; clip-path: none; font-size: 12px; color: var(--muted); }
  .usage-amount strong, .usage-rate strong, .usage-delta b { font-size: 15px; }
}
@media (max-width: 420px) {
  .usage-delta .context { position: absolute; width: 1px; height: 1px; clip-path: inset(50%); }
}
</style>
