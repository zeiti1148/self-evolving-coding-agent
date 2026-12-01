import { flushPromises, mount } from '@vue/test-utils'
import { createMemoryHistory, createRouter } from 'vue-router'
import { expect, it } from 'vitest'
import App from '../src/App.vue'
import { apiContextKey } from '../src/api/context'
import { createMockApi } from '../src/api/mock'

it('opens the real experiment snapshot without labeling its evidence as simulated data', async () => {
  const component = { template: '<p>页面内容</p>' }
  const router = createRouter({ history: createMemoryHistory(), routes: [
    { path: '/', component, meta: { title: '新建任务' } },
    { path: '/experiences', component },
    { path: '/experiments/transfer', component, meta: { title: '迁移实验', experimentSnapshot: true } },
  ] })
  await router.push('/')
  const wrapper = mount(App, { global: { plugins: [router], provide: {
    [apiContextKey as symbol]: { api: createMockApi(), mock: true, demoNotice: '模拟模式提示' },
  } } })
  try {
    expect(wrapper.get('.mode-badge').text()).toBe('模拟演示')
    expect(wrapper.find('.demo-notice').exists()).toBe(true)
    await wrapper.get('nav a[href="/experiments/transfer"]').trigger('click')
    await flushPromises()
    expect(router.currentRoute.value.path).toBe('/experiments/transfer')
    expect(wrapper.get('.mode-badge').text()).toBe('真实实验快照')
    expect(wrapper.find('.demo-notice').exists()).toBe(false)
    expect(wrapper.find('.warning-notice').exists()).toBe(false)
    expect(wrapper.get('.breadcrumbs').text()).toContain('迁移实验')
    await router.push('/')
    await flushPromises()
    expect(wrapper.get('.mode-badge').text()).toBe('模拟演示')
    expect(wrapper.find('.demo-notice').exists()).toBe(true)
  } finally { wrapper.unmount() }
})
