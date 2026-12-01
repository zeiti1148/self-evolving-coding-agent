<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import AppIcon from './components/AppIcon.vue'
import { useApiContext } from './api/context'
import { useTheme } from './features/theme'
const { theme, setTheme } = useTheme()
const { mock, demoNotice } = useApiContext()
const route = useRoute()
const isExperimentSnapshot = computed(() => route.meta.experimentSnapshot === true)
const key = `coding-agent-last-task-${mock ? 'mock' : 'http'}`
const lastTask = ref('')
const mainContent = ref<HTMLElement | null>(null)
try { lastTask.value = sessionStorage.getItem(key) ?? '' } catch { /* Optional convenience. */ }
watch(() => route.params.taskId, id => {
  if (typeof id === 'string') { lastTask.value = id; try { sessionStorage.setItem(key, id) } catch { /* Optional. */ } }
}, { immediate: true })
</script>
<template>
  <a class="skip-link" href="#main-content" @click.prevent="mainContent?.focus()">跳到主要内容</a>
  <div class="workbench-shell">
    <header class="workbench-header">
      <div class="workbench-header-inner">
        <RouterLink class="workbench-brand" to="/" aria-label="Coding Agent 首页">
          <span class="workbench-brand-icon"><AppIcon name="terminal" :size="21" /></span>
          <span><strong>Coding Agent</strong><small>代码修复工作台</small></span>
        </RouterLink>
        <nav class="primary-navigation" aria-label="主要导航">
          <RouterLink to="/" class="primary-link" exact-active-class="active"><AppIcon name="plus" :size="18" /><span>新建任务</span></RouterLink>
          <RouterLink v-if="lastTask" :to="`/tasks/${lastTask}`" class="primary-link" :class="{ active: route.path.startsWith('/tasks/') }" active-class="active"><AppIcon name="play" :size="18" /><span>任务执行</span></RouterLink>
          <span v-else class="primary-link unavailable" aria-disabled="true" title="提交任务后查看执行过程"><AppIcon name="play" :size="18" /><span>任务执行</span></span>
          <RouterLink to="/experiences" class="primary-link" active-class="active"><AppIcon name="book" :size="18" /><span>经验记录</span></RouterLink>
          <RouterLink to="/experiments/transfer" class="primary-link" active-class="active"><AppIcon name="chart" :size="18" /><span>迁移实验</span></RouterLink>
        </nav>
        <div class="theme-picker workbench-theme" role="group" aria-label="页面主题">
          <button type="button" aria-label="浅色" title="浅色主题" :aria-pressed="theme === 'light'" @click="setTheme('light')"><AppIcon name="sun" :size="17" /><span>浅色</span></button>
          <button type="button" aria-label="深色" title="深色主题" :aria-pressed="theme === 'dark'" @click="setTheme('dark')"><AppIcon name="moon" :size="17" /><span>深色</span></button>
        </div>
      </div>
    </header>
    <main id="main-content" ref="mainContent" class="workbench-main" tabindex="-1">
        <div class="workbench-context">
          <div class="breadcrumbs">工作台 <AppIcon name="chevron" :size="12" /><span>{{ route.meta.title }}</span></div>
          <span class="mode-badge" :class="{ live: !mock || isExperimentSnapshot }"><i></i>{{ isExperimentSnapshot ? '真实实验快照' : mock ? '模拟演示' : '后端连接模式' }}</span>
        </div>
        <div v-if="mock && !isExperimentSnapshot" class="demo-notice"><AppIcon name="code" :size="17" /><span>当前展示模拟执行过程与经验数据，不会实际调用模型或修改 Java 文件。</span></div>
        <p v-if="mock && demoNotice && !isExperimentSnapshot" class="warning-notice" role="status">{{ demoNotice }}</p>
        <RouterView />
    </main>
    <footer class="workbench-footer"><span>Coding Agent</span><span>代码修复与实验验证</span></footer>
  </div>
</template>
<style scoped>
.workbench-shell { min-height: 100dvh; display: flex; flex-direction: column; }
.workbench-header { background: var(--surface); border-bottom: 1px solid var(--line); }
.workbench-header-inner { max-width: 1440px; min-height: 80px; margin: 0 auto; padding: 0 40px; display: flex; align-items: center; gap: 48px; }
.workbench-brand { display: inline-flex; align-items: center; gap: 12px; color: var(--ink); flex-shrink: 0; }
.workbench-brand:hover { text-decoration: none; }
.workbench-brand-icon { width: 36px; height: 36px; display: grid; place-items: center; border-radius: 10px; background: var(--accent); color: var(--on-accent); }
.workbench-brand strong { font-size: 17px; line-height: 1.4; letter-spacing: -.3px; display: block; }
.workbench-brand small { font-size: 12px; color: var(--muted); display: block; margin-top: 2px; }
.primary-navigation { display: flex; align-self: stretch; align-items: center; gap: 8px; }
.primary-link { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 44px; padding: 10px 16px; font-size: 14px; color: var(--muted); border-radius: 8px; white-space: nowrap; }
.primary-link:hover { text-decoration: none; color: var(--ink); background: var(--surface-soft); }
.primary-link.active { background: var(--accent-soft); color: var(--accent); font-weight: 600; }
.primary-link.unavailable { color: var(--placeholder); cursor: default; background: transparent; }
.workbench-theme { margin-left: auto; flex-shrink: 0; gap: 2px; padding: 3px; border-radius: 9px; }
.workbench-theme button { min-width: 40px; min-height: 38px; padding: 8px 10px; font-size: 12px; }
.workbench-main { max-width: 1320px; width: 100%; padding: 32px 40px 64px; margin: 0 auto; flex: 1; min-width: 0; }
.workbench-context { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-bottom: 32px; }
.breadcrumbs { display: flex; gap: 10px; font-size: 12px; }
.mode-badge { padding: 4px 9px; font-size: 12px; border-radius: 5px; white-space: nowrap; }
.workbench-footer { width: 100%; max-width: 1320px; margin: 0 auto; padding: 24px 40px; display: flex; justify-content: space-between; gap: 16px; color: var(--muted); font-size: 12px; }
@media (max-width: 1100px) {
  .workbench-header-inner { gap: 24px; padding-inline: 32px; }
  .primary-link { padding-inline: 12px; }
  .workbench-theme button span { display: none; }
  .workbench-main { padding-inline: 32px; }
}
@media (max-width: 850px) {
  .workbench-header-inner { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 14px 24px; padding: 20px 24px 0; }
  .workbench-brand { grid-column: 1; grid-row: 1; }
  .workbench-theme { grid-column: 2; grid-row: 1; }
  .primary-navigation { grid-column: 1 / -1; grid-row: 2; display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: 4px; padding-bottom: 12px; }
  .primary-link { min-width: 0; }
  .workbench-main { padding: 28px 24px 48px; }
  .workbench-footer { padding-inline: 24px; }
}
@media (max-width: 520px) {
  .workbench-header-inner { padding: 16px 16px 0; gap: 12px; }
  .workbench-brand { gap: 9px; }
  .workbench-brand strong { font-size: 16px; }
  .workbench-brand small { font-size: 12px; }
  .workbench-brand-icon { width: 32px; height: 32px; border-radius: 8px; }
  .workbench-theme { padding: 2px; }
  .workbench-theme button { min-width: 36px; min-height: 44px; padding: 8px; }
  .primary-link { flex-direction: column; gap: 5px; min-height: 60px; padding: 8px 2px; font-size: 12px; }
  .workbench-main { padding: 24px 16px 40px; }
  .workbench-context { gap: 8px; margin-bottom: 24px; flex-wrap: wrap; }
  .breadcrumbs { font-size: 12px; }
  .mode-badge { font-size: 12px; }
  .workbench-footer { padding: 20px 16px calc(20px + env(safe-area-inset-bottom, 0px)); }
}
</style>
