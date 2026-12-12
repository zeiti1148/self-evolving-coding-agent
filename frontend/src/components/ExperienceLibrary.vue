<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { ExperienceFilters, ExperienceLibrary, ExperienceRecovery as Recovery, KnowledgeCard, LibraryFilters, ProjectLanguage } from '../api/contracts'
import { useApiContext } from '../api/context'
import AppIcon from './AppIcon.vue'
import ExperienceText from './ExperienceText.vue'
import ExperienceRecovery from './ExperienceRecovery.vue'
import { experienceTitle, knowledgeTitle } from '../utils/experiencePresentation'
import { createPagePolling } from '../utils/pagePolling'
const props = defineProps<{ filters: ExperienceFilters; refreshKey: number }>()
const emit = defineEmits<{ changed: []; activity: [] }>()
const { api } = useApiContext(), route = useRoute(), router = useRouter()
const query = (key: string) => typeof route.query[key] === 'string' ? String(route.query[key]) : ''
const data = ref<ExperienceLibrary | null>(null), error = ref(''), loading = ref(false), busy = ref(false)
const search = ref(query('q')), language = ref(query('language')), repository = ref(query('repository'))
const errorType = ref(query('error')), tag = ref(query('tag')), status = ref(['active','paused','unverified','merged'].includes(query('status')) ? query('status') : 'all')
const sort = ref(['relevance','sources'].includes(query('sort')) ? query('sort') : 'recent'), offset = ref(Math.max(0, Math.floor(Number(query('offset')) || 0)))
const selected = ref<KnowledgeCard | null>(null), detailTab = ref('content'), dialog = ref<HTMLDialogElement>()
const pageSize = 10, labels = { active: '可复用', paused: '暂停复用', unverified: '待验证' }
const languageLabels: Record<string, string> = { python: 'Python', java: 'Java', go: 'Go', cpp: 'C++' }
let controller: AbortController | undefined, writeController: AbortController | undefined
let debounce: ReturnType<typeof setTimeout> | undefined, generation = 0, disposed = false, failures = 0
const polling = createPagePolling()
const scanning = computed(() => ['pending', 'running'].includes(data.value?.history_scan?.state ?? ''))
const counts = computed(() => data.value?.summary)
const total = computed(() => data.value?.total ?? data.value?.items.length ?? 0)
const filterCount = computed(() => [language.value, repository.value, errorType.value, tag.value].filter(Boolean).length)
const showFilters = ref(filterCount.value > 0)
const filtered = computed(() => !!(search.value || filterCount.value || status.value !== 'all'))
const categories = computed(() => [
  { key: 'all', label: '全部', count: counts.value?.knowledge_cards ?? 0 },
  { key: 'active', label: '可复用', count: counts.value?.active ?? 0 },
  { key: 'unverified', label: '待验证', count: counts.value?.unverified ?? 0 },
  { key: 'paused', label: '暂停复用', count: counts.value?.paused ?? 0 },
  { key: 'merged', label: '已归并', count: counts.value?.merged ?? 0 },
])
function parameters(): LibraryFilters {
  return { ...props.filters, ...(search.value.trim() ? { q: search.value.trim() } : {}),
    ...(language.value ? { language: language.value as ProjectLanguage } : {}),
    ...(repository.value ? { repository_id: repository.value } : {}), ...(errorType.value ? { error_type: errorType.value } : {}),
    ...(tag.value ? { tag: tag.value } : {}), ...(status.value === 'merged' ? { merged: true } : status.value !== 'all' ? { state: status.value as LibraryFilters['state'] } : {}),
    sort: sort.value as LibraryFilters['sort'], limit: pageSize, offset: offset.value }
}
function remember() {
  void router.replace({ query: { ...route.query, view: 'knowledge', q: search.value || undefined, language: language.value || undefined,
    repository: repository.value || undefined, error: errorType.value || undefined, tag: tag.value || undefined,
    status: status.value === 'all' ? undefined : status.value, sort: sort.value === 'recent' ? undefined : sort.value,
    offset: offset.value || undefined, card: selected.value?.id } })
}
async function open(card: KnowledgeCard, tab = 'content') {
  selected.value = card; detailTab.value = tab; remember(); await nextTick()
  if (dialog.value && !dialog.value.open) dialog.value.showModal?.()
}
function close() { dialog.value?.close?.(); selected.value = null; remember() }
async function load() {
  if (!api.getExperienceLibrary || disposed) return
  polling.cancel()
  controller?.abort(); const active = new AbortController(); controller = active; const current = ++generation
  loading.value = true
  try {
    const value = await api.getExperienceLibrary(parameters(), active.signal)
    if (disposed || active.signal.aborted || generation !== current) return
    data.value = value; error.value = ''; failures = 0
    const updated = value.items.find(card => card.id === selected.value?.id)
    if (updated) selected.value = updated
    if (!selected.value && query('card')) {
      const card = value.items.find(item => item.id === query('card')) || (await api.getExperienceLibrary({card_id:query('card'),limit:1},active.signal)).items[0]
      if (card && !disposed && !active.signal.aborted && current===generation) await open(card, 'recovery')
    }
    if (!value.items.length && offset.value && total.value <= offset.value) { offset.value = 0; remember(); void load() }
  } catch (cause) { if (!active.signal.aborted && !disposed && generation === current) { failures++; error.value = cause instanceof Error ? cause.message : '经验目录读取失败' } }
  finally {
    if (!disposed && generation === current) {
      loading.value = false
      const working = scanning.value || data.value?.items.some(card => ['pending','running','waiting_task'].includes(card.recovery?.state ?? ''))
      polling.schedule(() => void load(), failures ? Math.min(30000, 5000 * 2 ** Math.min(failures, 3)) : working ? 5000 : 30000)
    }
  }
}
function apply() { if (debounce) clearTimeout(debounce); offset.value = 0; remember(); void load() }
function reset() { search.value = ''; language.value = ''; repository.value = ''; errorType.value = ''; tag.value = ''; status.value = 'all'; apply() }
function page(next: number) { offset.value = next; remember(); void load() }
async function scan() {
  if (!api.scanExperienceHistory || busy.value || scanning.value) return
  busy.value = true; writeController = new AbortController()
  try { await api.scanExperienceHistory(data.value?.history_scan?.state === 'failed', writeController.signal); if (!disposed) { await load(); emit('changed') } }
  catch (cause) { if (!disposed) error.value = cause instanceof Error ? cause.message : '整理未完成' }
  finally { if (!disposed) busy.value = false }
}
function recovered(value: Recovery) {
  if (selected.value?.id === value.card_id) selected.value = { ...selected.value, recovery: value,
    ...(value.state === 'succeeded' && value.after ? { state: value.after.state, summary: value.after.summary, reuse_mode: 'scoped' as const, reuse_scope: value.scope } : {}) }
  void load()
}
watch(search, () => { if (debounce) clearTimeout(debounce); debounce = setTimeout(apply, 300) })
watch(() => query('card'), id => {
  if (id === selected.value?.id || (!id && !selected.value)) return
  dialog.value?.close?.(); selected.value = null
  if (id) void load()
})
watch(() => [props.filters, props.refreshKey], load, { immediate: true, deep: true })
onBeforeUnmount(() => { disposed = true; generation++; controller?.abort(); writeController?.abort(); polling.dispose(); if (debounce) clearTimeout(debounce) })
</script>

<template>
  <section class="knowledge-catalog panel" aria-label="经验分类检索">
    <form class="catalog-search" @submit.prevent="apply">
      <label class="search-field">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true">
          <circle cx="10.5" cy="10.5" r="7.5" /><path d="m16 16 5 5" />
        </svg>
        <input v-model="search" type="search" maxlength="300" placeholder="搜索问题或修复方案" aria-label="搜索经验" title="可搜索问题、函数、文件、标签或解决方案" />
      </label>
      <button class="button primary" type="submit">搜索</button>
      <button class="button secondary toggle-filters" type="button" :aria-expanded="showFilters" aria-controls="catalog-facets" @click="showFilters = !showFilters">
        筛选<span v-if="filterCount">{{ filterCount }}<span class="sr-only"> 项已生效</span></span>
        <AppIcon name="chevron-down" :size="16" />
      </button>
      <select v-model="sort" aria-label="经验排序" @change="apply">
        <option value="recent">最近更新</option>
        <option value="relevance">相关程度</option>
        <option value="sources">来源数量</option>
      </select>
      <button v-if="filtered" class="text-button" type="button" @click="reset">清除筛选</button>
    </form>
    <div v-show="showFilters" id="catalog-facets" class="catalog-filters">
      <label>项目<select v-model="repository" aria-label="按项目筛选" @change="apply"><option value="">全部项目</option><option v-for="item in data?.facets?.repositories" :key="item.value" :value="item.value">{{item.label}} ({{item.count}})</option></select></label>
      <label>语言<select v-model="language" aria-label="按语言筛选" @change="apply"><option value="">全部语言</option><option v-for="item in data?.facets?.languages" :key="item.value" :value="item.value">{{languageLabels[item.value] || item.label}} ({{item.count}})</option></select></label>
      <label>问题类型<select v-model="errorType" aria-label="按问题类型筛选" @change="apply"><option value="">全部类型</option><option v-for="item in data?.facets?.error_types" :key="item.value" :value="item.value">{{item.label}} ({{item.count}})</option></select></label>
      <label>技术标签<select v-model="tag" aria-label="按技术标签筛选" @change="apply"><option value="">全部标签</option><option v-for="item in data?.facets?.tags" :key="item.value" :value="item.value">{{item.label}} ({{item.count}})</option></select></label>
    </div>
    <div class="catalog-status-row">
      <nav aria-label="按复用状态筛选">
        <button v-for="category in categories" :key="category.key" :aria-pressed="status===category.key" @click="status=category.key;apply()">{{category.label}}<b>{{data ? category.count : '—'}}</b></button>
      </nav>
    </div>
    <p v-if="error" class="error-notice" role="alert">{{error}} <button class="text-button" @click="load">重新读取</button></p>
    <div class="catalog-table-wrap" :aria-busy="loading">
      <table class="catalog-table">
        <caption class="sr-only">经验检索结果</caption>
        <thead>
          <tr><th scope="col">经验 / 修复目标</th><th scope="col">所属项目</th><th scope="col">状态</th><th scope="col">来源 / 验证</th><th scope="col">操作</th></tr>
        </thead>
        <tbody>
        <tr v-for="card in data?.items" :key="card.id" data-testid="knowledge-row">
          <td><button class="row-title" @click="open(card)">{{knowledgeTitle(card)}}</button><div class="row-context"><span>{{languageLabels[card.language]}}</span><span>{{card.error_type || '未分类'}}</span><span v-if="card.symbols?.length" :title="card.symbols.join('、')">{{card.symbols[0]}}</span></div></td>
          <td class="project-cell"><span :title="card.project_labels?.join('、')">{{card.project_labels?.[0] || (card.kind==='principle'?'跨项目原则':'未关联项目')}}</span><small v-if="(card.project_labels?.length || 0)>1">另 {{card.project_labels!.length-1}} 个项目</small></td>
          <td><span class="state-tag" :class="card.state">{{card.reuse_mode==='scoped'?'限定范围可复用':labels[card.state]}}</span><small v-if="card.recovery&&['pending','running','waiting_task'].includes(card.recovery.state)">正在补充验证</small></td>
          <td class="evidence-cell"><span>{{card.source_count}} 份来源<span v-if="card.merged"> · 已归并</span></span><small>{{card.evidence_count?card.evidence_count+' 份验证依据':'缺少测试证据'}}</small></td>
          <td><button class="text-button row-action" @click="open(card,card.state==='active'?'content':'recovery')">{{card.state==='active'?'查看':'补证 / 恢复'}}<AppIcon name="chevron" :size="15" /></button></td>
        </tr>
      </tbody></table>
      <p v-if="!data&&!error" class="catalog-empty" role="status">正在读取经验目录…</p>
      <div v-else-if="data && !error && !data.items.length" class="catalog-empty" role="status">
        <AppIcon name="book" :size="28" />
        <p>{{ filtered || Object.keys(filters).length ? '没有符合条件的经验' : '还没有经验记录' }}</p>
        <button v-if="filtered" class="text-button" @click="reset">清除筛选</button>
      </div>
    </div>
    <div v-if="data" class="catalog-pagination">
      <span>共 {{total}} 条<span v-if="total"> · 第 {{Math.floor(offset/pageSize)+1}} / {{Math.max(1,Math.ceil(total/pageSize))}} 页</span><span v-if="loading"> · 更新中</span></span>
      <div>
        <button class="button secondary small" :disabled="!offset||loading" @click="page(Math.max(0,offset-pageSize))">上一页</button>
        <button class="button secondary small" :disabled="loading||data.next_offset==null" @click="page(data!.next_offset!)">下一页</button>
      </div>
    </div>
    <div class="catalog-secondary">
      <details data-testid="metric-guide">
        <summary>状态与计数说明<AppIcon class="disclosure-chevron" name="chevron-down" :size="16" /></summary>
        <dl>
          <dt>可复用</dt><dd>验证通过的规则。限定范围可复用要求项目、代码版本和测试配置一致，其他项目仍需补证。</dd>
          <dt>待验证</dt><dd>缺少可核对的真实测试。关联正常修复任务，完成验证后才能进入自动修复。</dd>
          <dt>暂停复用</dt><dd>存在冲突或证据失效，暂不向修复任务提供，不代表原任务修复失败。点击“补证 / 恢复”重新验证。</dd>
          <dt>已归并</dt><dd>多份来源整理为一条知识，原文仍可追溯。它是以上状态的子集，不能再次相加。</dd>
        </dl>
        <p>计数随项目、语言、类型、标签变化。状态和搜索进一步缩小结果。一次修复可以产生多条经验。</p>
      </details>
      <button class="text-button" @click="emit('activity')">合并与冲突记录</button>
      <button v-if="api.scanExperienceHistory" class="text-button" :disabled="busy||scanning" @click="scan" data-testid="scan-history">{{busy||scanning?'正在整理…':'整理历史经验'}}</button>
    </div>
    <p v-if="data?.history_scan" class="scan-notice" role="status">
      <template v-if="data.history_scan.state==='succeeded'">历史整理：{{data.history_scan.scanned}} 份已检查 · {{data.history_scan.groups}} 组归并，当前复用状态见目录。</template>
      <template v-else>{{data.history_scan.notice}}</template>
    </p>
    <dialog ref="dialog" class="knowledge-detail" aria-labelledby="knowledge-detail-title" @cancel.prevent="close" @click="($event.target===dialog)&&close()">
      <template v-if="selected">
        <header class="detail-heading">
          <div>
            <span class="state-tag" :class="selected.state">{{selected.reuse_mode==='scoped'?'限定范围可复用':labels[selected.state]}}</span>
            <h2 id="knowledge-detail-title">{{knowledgeTitle(selected)}}</h2>
            <p>{{selected.project_labels?.join(' · ') || selected.title}}</p>
          </div>
          <button class="close-detail" aria-label="关闭经验详情" autofocus @click="close">×</button>
        </header>
        <nav class="detail-tabs" aria-label="经验详情栏目">
          <button :aria-pressed="detailTab==='content'" @click="detailTab='content'">方案与边界</button>
          <button :aria-pressed="detailTab==='recovery'" @click="detailTab='recovery'">验证与恢复</button>
          <button :aria-pressed="detailTab==='sources'" @click="detailTab='sources'">来源与合并 <b>{{selected.source_count}}</b></button>
        </nav>
        <div class="detail-body">
          <section v-if="detailTab==='content'" class="content-detail">
            <h3>解决方案</h3>
            <ExperienceText :text="selected.summary" :limit="260" />
            <p class="detail-reason">{{selected.reason}}</p>
            <h3>根因</h3>
            <ExperienceText :text="selected.root_cause" :limit="180" />
            <h3>适用条件</h3>
            <ul v-if="selected.applicability.length"><li v-for="value in selected.applicability" :key="value">{{value}}</li></ul>
            <p v-else>需结合目标项目验证。</p>
            <template v-if="selected.constraints.length">
              <h3>业务约束</h3>
              <ul><li v-for="value in selected.constraints" :key="value">{{value}}</li></ul>
            </template>
            <div class="detail-tags">
              <button v-for="value in selected.tags" :key="value" @click="tag=value;showFilters=true;close();apply()">{{value}}</button>
            </div>
            <button class="button secondary small" @click="detailTab='recovery'">查看验证过程与复用范围</button>
          </section>
          <ExperienceRecovery v-if="detailTab==='recovery'" :key="selected.id" :card="selected" @changed="recovered" />
          <section v-if="detailTab==='sources'" class="source-detail">
            <div v-if="selected.merged" class="merge-result">
              <strong>{{selected.source_count}} 份原始来源 → 1 条知识</strong>
              <p>{{selected.grouping_reason || selected.reason}}</p>
              <p v-if="selected.state==='unverified'">归并不等于验证通过：暂不自动复用。</p>
            </div>
            <h3>处理后的方案</h3>
            <ExperienceText :text="selected.summary" :limit="180" />
            <h3>原始来源 · 完整保留</h3>
            <article v-for="(source,index) in selected.sources" :key="source.id">
              <div class="source-heading">
                <b>{{index+1}}. {{experienceTitle(source)}}</b>
                <small>{{new Date(source.created_at).toLocaleDateString('zh-CN')}}</small>
              </div>
              <ExperienceText :text="source.solution" :limit="140" />
              <RouterLink :to="{path:'/experiences',query:{id:source.id,view:'originals'}}">查看原文与来源任务 <AppIcon name="arrow" :size="15" /></RouterLink>
            </article>
          </section>
        </div>
      </template>
    </dialog>
  </section>
</template>

<style scoped>
.knowledge-catalog { --inset: 24px; }
.catalog-search, .catalog-status-row, .catalog-pagination, .catalog-secondary {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding-inline: var(--inset);
}
.catalog-search { padding-top: var(--inset); }
.search-field { flex: 1; position: relative; min-width: 0; margin: 0; }
.search-field svg { position: absolute; top: 50%; left: 14px; transform: translateY(-50%); color: var(--muted); }
.search-field input { height: 44px; padding: 8px 12px 8px 42px; font-weight: 400; }
.search-field input::placeholder { color: var(--muted); }
.catalog-search .button { padding-block: 8px; }
.toggle-filters[aria-expanded="true"] {
  color: var(--accent);
  background: var(--accent-soft);
  border-color: var(--accent-border);
}
.toggle-filters[aria-expanded="true"] svg { transform: rotate(180deg); }
.toggle-filters > span { color: var(--accent); }
.catalog-filters {
  display: grid;
  grid-template-columns: 1.4fr 1fr 1.2fr 1fr;
  gap: 16px;
  padding: 16px var(--inset) 0;
}
.catalog-filters label { min-width: 0; color: var(--muted); margin: 0; font-size: 13px; }
.catalog-filters select, .catalog-search select {
  padding: 8px 12px;
  text-overflow: ellipsis;
  font-weight: 400;
}
.catalog-filters select { margin-top: 6px; }
.catalog-status-row { justify-content: space-between; padding-block: 16px; }
.catalog-status-row nav { display: flex; gap: 4px; flex-wrap: wrap; }
.catalog-status-row button {
  padding: 8px 12px;
  border-radius: 8px;
  color: var(--muted);
  background: transparent;
  white-space: nowrap;
  font-size: 14px;
}
.catalog-status-row b { font-size: 12px; margin-left: 8px; font-variant-numeric: tabular-nums; }
.catalog-status-row button:hover { background: var(--surface-soft); color: var(--ink); }
.catalog-status-row button[aria-pressed="true"] { color: var(--accent); background: var(--accent-soft); font-weight: 600; }
.catalog-search select { height: 44px; width: auto; padding-block: 6px; }
.knowledge-catalog > .error-notice { margin: 0 var(--inset) 16px; }

.catalog-table { width: 100%; table-layout: fixed; border-collapse: collapse; }
.catalog-table th {
  text-align: left;
  font-size: 13px;
  font-weight: 600;
  color: var(--muted);
  background: var(--surface-soft);
  padding: 12px;
  border-block: 1px solid var(--line);
}
.catalog-table th:nth-child(2) { width: 19%; }
.catalog-table th:nth-child(3) { width: 16%; }
.catalog-table th:nth-child(4) { width: 16%; }
.catalog-table th:last-child { width: 124px; }
.catalog-table td {
  vertical-align: middle;
  padding: 18px 12px;
  font-size: 14px;
  overflow-wrap: anywhere;
}
.catalog-table :is(th, td):last-child { text-align: right; }
@media (min-width: 881px) {
  .catalog-table :is(th, td):first-child { padding-left: var(--inset); }
  .catalog-table :is(th, td):last-child { padding-right: var(--inset); }
}
.catalog-table tbody tr + tr { border-top: 1px solid var(--line); }
.catalog-table tbody tr:is(:hover, :focus-within) { background: var(--surface-soft); }
.row-title, .project-cell > span {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  line-height: 1.6;
}
.row-title {
  max-width: 100%;
  background: transparent;
  color: var(--ink);
  padding: 0;
  font-size: 15px;
  font-weight: 600;
  text-align: left;
}
.row-title:hover { color: var(--accent); }
.row-context {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 6px;
  font-size: 12px;
  color: var(--muted);
  white-space: nowrap;
}
.row-context span:first-child { font-weight: 600; color: var(--accent); }
.row-context span:not(:first-child) { overflow: hidden; text-overflow: ellipsis; }
.row-context span:last-child:not(:first-child) { flex-shrink: 2; }
.catalog-table small { display: block; color: var(--muted); font-size: 12px; margin-top: 4px; }
.state-tag {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  font-size: 12px;
  font-weight: 500;
  border-radius: 6px;
  padding: 4px 8px;
  color: var(--success);
  background: var(--success-bg);
}
.state-tag::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; flex: none; }
.state-tag.paused { color: var(--danger); background: var(--danger-bg); }
.state-tag.unverified { color: var(--warning); background: var(--warning-bg); }
.knowledge-catalog .text-button, .catalog-pagination .button { font-size: 13px; }
.row-action { display: inline-flex; align-items: center; gap: 4px; min-height: 36px; }
.catalog-empty {
  display: grid;
  justify-items: center;
  gap: 8px;
  padding: 40px var(--inset);
  color: var(--muted);
}
.catalog-pagination, .catalog-secondary {
  padding-block: 16px;
  border-top: 1px solid var(--line);
  color: var(--muted);
  font-size: 13px;
}
.catalog-pagination { justify-content: space-between; font-variant-numeric: tabular-nums; }
.catalog-pagination > div { display: flex; gap: 8px; }
.catalog-secondary { align-items: flex-start; gap: 8px 20px; }
.catalog-secondary details { flex: 1; }
.catalog-secondary summary { display: flex; align-items: center; gap: 6px; width: fit-content; padding-block: 2px; }
.catalog-secondary summary:hover { color: var(--ink); }
.catalog-secondary dl { display: grid; grid-template-columns: auto 1fr; gap: 8px 16px; }
.catalog-secondary dt { color: var(--ink); font-weight: 600; }
.catalog-secondary dd { margin: 0; }
.scan-notice { color: var(--muted); font-size: 13px; padding: 0 var(--inset) 16px; }

.knowledge-detail {
  --inset: 28px;
  position: fixed;
  inset: 0 0 0 auto;
  margin: 0;
  width: min(640px, 100vw);
  max-width: 100vw;
  height: 100dvh;
  max-height: 100dvh;
  overflow: auto;
  overscroll-behavior: contain;
  padding: 0;
  background: var(--surface);
  color: var(--ink);
  border: none;
  box-shadow: var(--panel-shadow);
}
.knowledge-detail::backdrop { background: rgb(12 22 47 / 38%); }
.detail-heading { display: flex; gap: 16px; align-items: flex-start; justify-content: space-between; padding: var(--inset) var(--inset) 16px; }
.detail-heading > div { min-width: 0; overflow-wrap: anywhere; }
.detail-heading h2 { font-size: 21px; line-height: 1.5; margin: 10px 0 6px; }
.detail-heading p { color: var(--muted); font-size: 13px; }
.close-detail { flex: none; width: 40px; height: 40px; font-size: 24px; border-radius: 8px; background: var(--surface-soft); color: var(--muted); }
.close-detail:hover { color: var(--ink); background: var(--hover); }
.detail-tabs {
  display: flex;
  gap: 24px;
  padding: 0 var(--inset);
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--surface);
  border-bottom: 1px solid var(--line);
}
.detail-tabs button { background: transparent; padding: 12px 0; font-size: 14px; color: var(--muted); border-bottom: 2px solid transparent; }
.detail-tabs button[aria-pressed="true"] { border-color: currentColor; color: var(--accent); font-weight: 600; }
.detail-tabs b { font-size: 12px; margin-left: 4px; }
.detail-body { padding: 24px var(--inset) 40px; font-size: 14px; overflow-wrap: anywhere; line-height: 1.8; }
.detail-body h3 { font-size: 15px; margin: 24px 0 8px; }
.detail-body h3:first-child { margin-top: 0; }
.detail-body :deep(.experience-text p) { font-size: 14px; }
.content-detail ul { padding-left: 20px; margin: 0; }
.detail-reason { color: var(--muted); font-size: 13px; margin-top: 8px; }
.detail-tags { display: flex; gap: 8px; flex-wrap: wrap; margin: 16px 0; }
.detail-tags button {
  font-size: 13px;
  border: 1px solid var(--line);
  background: var(--surface-soft);
  color: var(--accent);
  padding: 5px 10px;
  border-radius: 6px;
  max-width: 100%;
}
.detail-tags button:hover { border-color: var(--accent); }
.merge-result { padding: 16px; background: var(--accent-soft); border-radius: 8px; }
.merge-result p { margin-top: 6px; }
.source-detail article { border-top: 1px solid var(--line); padding: 16px 0; }
.source-heading { display: flex; gap: 12px; justify-content: space-between; margin-bottom: 8px; }
.source-heading small { flex: none; color: var(--muted); font-size: 12px; }
.source-detail article > a { display: inline-flex; gap: 6px; align-items: center; font-size: 13px; margin-top: 8px; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }

@media (max-width: 880px) {
  .knowledge-catalog { --inset: 16px; }
  .catalog-filters { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  .catalog-status-row button { padding-inline: 8px; }
  .catalog-table, .catalog-table tbody { display: block; }
  .catalog-table thead { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
  .catalog-table tbody tr {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    align-items: center;
    gap: 10px 12px;
    padding: 16px var(--inset);
    border-top: 1px solid var(--line);
  }
  .catalog-table tbody tr td { padding: 0; min-width: 0; }
  .catalog-table td:first-child { grid-column: 1 / -1; }
  .catalog-table td:nth-child(3) { text-align: right; }
  .catalog-table .project-cell, .catalog-table .evidence-cell { font-size: 13px; }
  .evidence-cell small { margin: 0; }
  .row-action { min-height: 44px; padding-inline: 0; }
}
@media (max-width: 680px) {
  .catalog-search { display: grid; grid-template-columns: auto auto minmax(0,1fr) auto; gap: 8px; }
  .catalog-search .button { padding-inline: 12px; }
  .search-field { grid-column: 1 / 4; }
  .search-field input { font-size: 16px; }
  .catalog-search .text-button { grid-column: 3 / -1; justify-self: end; }
  .catalog-status-row { gap: 8px; padding-block: 12px; }
  .catalog-status-row nav { width: 100%; display: grid; gap: 2px; grid-template-columns: repeat(5,minmax(0,1fr)); }
  .catalog-status-row button { font-size: 13px; min-height: 44px; padding: 6px 0; }
  .catalog-status-row b { display: block; font-size: 13px; line-height: 1.5; margin-left: 0; }
  .catalog-filters select, .catalog-search select { padding-inline: 8px; font-size: 16px; min-height: 44px; }
  .catalog-pagination .button { padding-inline: 10px; }
  .catalog-secondary { gap: 0 12px; }
  .catalog-secondary details { flex-basis: 100%; }
  .catalog-secondary summary { min-height: 44px; }
  .catalog-secondary .text-button { padding-inline: 0; }
  .knowledge-detail { --inset: 16px; }
  .detail-heading h2 { font-size: 18px; }
  .detail-tabs { justify-content: space-between; gap: 8px; }
  .detail-tabs button { font-size: 13px; }
  .source-heading { flex-wrap: wrap; gap: 4px; }
}
@media (max-width: 380px) {
  .catalog-search .button { padding-inline: 8px; gap: 4px; }
  .catalog-status-row button { font-size: 12px; }
  .catalog-search { column-gap: 5px; }
  .catalog-search select { padding-inline: 4px; }
  .catalog-search .button { font-size: 13px; }
  .search-field svg { left: 9px; }
  .search-field input { padding-inline: 32px 4px; }
}
</style>
