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
          <img :src="'/favicon.svg'" width="35" height="35" alt="" />
          <strong>Coding Agent</strong>
        </RouterLink>
        <nav class="primary-navigation" aria-label="主要导航">
          <RouterLink to="/" class="primary-link" exact-active-class="active"><AppIcon name="plus" :size="18" /><span>新建任务</span></RouterLink>
          <RouterLink v-if="lastTask" :to="`/tasks/${lastTask}`" class="primary-link" :class="{ active: route.path.startsWith('/tasks/') }" active-class="active"><AppIcon name="run" :size="18" /><span>任务执行</span></RouterLink>
          <span v-else class="primary-link unavailable" aria-disabled="true" title="提交任务后查看执行过程"><AppIcon name="run" :size="18" /><span>任务执行</span></span>
          <RouterLink to="/experiences" class="primary-link" active-class="active"><AppIcon name="book" :size="18" /><span>经验记录</span></RouterLink>
          <RouterLink to="/experiments/transfer" class="primary-link" active-class="active"><AppIcon name="experiment" :size="18" /><span>迁移实验</span></RouterLink>
        </nav>
        <div class="header-tools">
          <span class="mode-badge" :class="{ live: !mock || isExperimentSnapshot }" :title="mock && !isExperimentSnapshot ? '只展示模拟数据，不调用模型或修改文件' : undefined">
            <i aria-hidden="true"></i>{{ isExperimentSnapshot ? '真实实验快照' : mock ? '模拟演示' : '后端连接模式' }}
          </span>
          <div class="theme-picker workbench-theme" role="group" aria-label="页面主题">
            <button type="button" aria-label="浅色" title="浅色主题" :aria-pressed="theme === 'light'" @click="setTheme('light')"><AppIcon name="sun" :size="17" /></button>
            <button type="button" aria-label="深色" title="深色主题" :aria-pressed="theme === 'dark'" @click="setTheme('dark')"><AppIcon name="moon" :size="17" /></button>
          </div>
        </div>
      </div>
    </header>
    <main id="main-content" ref="mainContent" class="workbench-main" tabindex="-1">
      <div class="breadcrumbs" :class="{ 'top-level': !/\/(tests|changes)$/.test(route.path) }">
        <RouterLink v-if="route.params.taskId" :to="'/tasks/' + route.params.taskId">任务执行</RouterLink>
        <span v-else>工作台</span>
        <AppIcon name="chevron" :size="12" /><span>{{ route.meta.title }}</span>
      </div>
      <p v-if="mock && demoNotice && !isExperimentSnapshot" class="warning-notice" role="status">{{ demoNotice }}</p>
      <RouterView />
    </main>
    <footer v-if="mock && !isExperimentSnapshot" class="demo-notice">
      <AppIcon name="code" :size="16" />使用模拟数据演示任务与经验，不调用模型或修改项目文件。
    </footer>
  </div>
</template>
<style scoped>
.workbench-shell { min-height: 100dvh; display: flex; flex-direction: column; --gutter: clamp(24px, 4vw, 48px); }
.workbench-header { background: var(--surface); border-bottom: 1px solid var(--line); }
.workbench-header-inner, .workbench-main, .demo-notice {
  width: 100%; max-width: calc(1200px + var(--gutter) * 2); margin-inline: auto; padding-inline: var(--gutter);
}
.workbench-header-inner { display: flex; align-items: center; gap: clamp(24px, 4vw, 64px); min-height: 74px; }
.workbench-brand { display: inline-flex; align-items: center; gap: 11px; color: var(--ink); flex-shrink: 0; }
.workbench-brand:hover, .primary-link:hover { text-decoration: none; }
.workbench-brand img { box-shadow: 0 3px 8px var(--button-shadow); border-radius: 10px; }
.workbench-brand strong { font-size: 19px; line-height: 1.4; letter-spacing: -.5px; }
.primary-navigation { display: flex; align-items: center; gap: 6px; }
.primary-link { display: inline-flex; align-items: center; justify-content: center; gap: 8px; min-height: 42px; padding: 8px clamp(10px, 1.2vw, 18px); font-size: 14px; color: var(--muted); border-radius: 10px; white-space: nowrap; }
.primary-link:hover { color: var(--ink); background: var(--surface-soft); }
.primary-link.active { background: var(--accent-soft); color: var(--accent); font-weight: 600; }
.primary-link.unavailable { color: var(--placeholder); cursor: default; background: transparent; }
.primary-link.unavailable svg { opacity: .65; }
.header-tools { display: flex; align-items: center; gap: 22px; margin-left: auto; }
.mode-badge, .mode-badge.live { color: var(--muted); border: 0; background: none; padding: 0; gap: 9px; font-size: 12px; }
.mode-badge i { width: 7px; height: 7px; background: #ce8d23; box-shadow: 0 0 0 4px var(--warning-bg); }
.mode-badge.live i { background: #19ab85; box-shadow: 0 0 0 4px var(--success-bg); }
.workbench-theme { flex-shrink: 0; gap: 1px; padding: 3px; border: none; border-radius: 10px; background: var(--hover); }
.workbench-theme button { min-width: 34px; min-height: 32px; padding: 6px; }
.workbench-theme button[aria-pressed=true] { border-color: transparent; box-shadow: 0 1px 4px #17284c1c; }
.workbench-main { padding-block: 36px 48px; flex: 1; min-width: 0; }
.breadcrumbs { gap: 9px; margin-bottom: 18px; }
.breadcrumbs.top-level { display: none; }
.demo-notice { margin-block: -16px 0; padding-block: 0 calc(24px + env(safe-area-inset-bottom, 0px)); justify-content: center; border: none; background: none; }
.warning-notice { margin: 0 0 20px; }
@media (max-width: 1000px) {
  .workbench-header-inner, .header-tools { gap: 16px; }
  .primary-navigation { gap: 2px; }
  .primary-link { padding-inline: 9px; gap: 6px; }
}
@media (max-width: 885px) {
  .workbench-header-inner { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 10px; padding-block: 14px 10px; }
  .header-tools { grid-column: 2; grid-row: 1; }
  .primary-navigation { grid-column: 1 / -1; display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: 4px; }
  .primary-link { min-width: 0; min-height: 44px; }
  .workbench-main { padding-block: 26px 40px; }
}
@media (max-width: 600px) {
  .workbench-shell { --gutter: 16px; }
  .workbench-brand { gap: 8px; }
  .workbench-brand strong { font-size: 16px; }
  .workbench-brand img { width: 31px; height: 31px; }
  .workbench-theme { padding: 2px; }
  .workbench-theme button { min-width: 36px; min-height: 36px; }
  .primary-link { font-size: 13px; padding: 8px 2px; }
  .workbench-main { padding-top: 22px; }
}
@media (max-width: 460px) {
  .primary-link svg { display: none; }
  .header-tools { gap: 12px; }
  .mode-badge, .mode-badge.live { font-size: 11px; gap: 7px; }
}
@media (max-width: 360px) {
  .workbench-brand strong { font-size: 14px; }
  .workbench-brand img { width: 25px; height: 25px; border-radius: 7px; }
  .workbench-brand, .workbench-header-inner { column-gap: 6px; }
  .workbench-theme button { min-width: 32px; }
}
</style>
