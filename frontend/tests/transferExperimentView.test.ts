import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import TransferExperimentView from '../src/views/TransferExperimentView.vue'

describe('completed experience transfer experiment', () => {
  it('reports the negative result with full denominators and changes comparison scope', async () => {
    const wrapper = mount(TransferExperimentView)
    expect(wrapper.get('h1').text()).toBe('经验迁移实验')
    expect(wrapper.text()).toContain('本轮未观察到修复成功率提升')
    expect(wrapper.findAll('[data-testid="transfer-group"]').map(group => group.get('[data-testid="success-denominator"]').text())).toEqual(['6 / 6', '6 / 6', '6 / 6'])
    expect(wrapper.get('[data-testid="transfer-comparison"]').text()).toContain('+7.0%')
    expect(wrapper.get('[data-testid="transfer-comparison"]').text()).toContain('+5.3%')
    const pagination = wrapper.findAll('button').find(button => button.text() === '分页窗口')!
    await pagination.trigger('click')
    expect(pagination.attributes('aria-pressed')).toBe('true')
    expect(wrapper.findAll('[data-testid="success-denominator"]').map(value => value.text())).toEqual(['3 / 3', '3 / 3', '3 / 3'])
    expect(wrapper.get('[data-testid="transfer-comparison"]').text()).toContain('−6.9%')
    expect(wrapper.text()).toContain('助手预选')
    wrapper.unmount()
  })

  it('filters the completed ledger without changing the comparison denominator and expands actual test and diff evidence', async () => {
    const wrapper = mount(TransferExperimentView)
    expect(wrapper.findAll('[data-testid="transfer-run-row"]')).toHaveLength(18)
    const taskFilter = wrapper.get<HTMLSelectElement>('#transfer-run-case')
    const paginationOption = taskFilter.findAll('option').find(option => option.text() === '分页窗口')!
    await taskFilter.setValue(paginationOption.attributes('value'))
    await wrapper.get('#transfer-run-condition').setValue('manual')
    expect(wrapper.findAll('[data-testid="transfer-run-row"]')).toHaveLength(3)
    expect(wrapper.findAll('[data-testid="success-denominator"]').map(value => value.text())).toEqual(['6 / 6', '6 / 6', '6 / 6'])
    const first = wrapper.get('[data-testid="transfer-run-row"] button')
    await first.trigger('click')
    expect(first.attributes('aria-expanded')).toBe('true')
    expect(wrapper.get('[data-testid="transfer-run-detail"]').text()).toContain('目标测试')
    expect(wrapper.findAll('[data-testid="transfer-test-case"]')).toHaveLength(20)
    expect(wrapper.get('[data-testid="transfer-run-diff"]').text()).toContain('positions.py')
    const second = wrapper.findAll('[data-testid="transfer-run-row"] button')[1]!
    await second.trigger('click')
    expect(wrapper.findAll('[data-testid="transfer-run-detail"]')).toHaveLength(1)
    expect(first.attributes('aria-expanded')).toBe('false')
    wrapper.unmount()
  })

  it('offers a complete sanitized snapshot and clearly keeps the follow-up out of measured results', () => {
    const wrapper = mount(TransferExperimentView)
    const download = wrapper.get<HTMLAnchorElement>('[data-testid="transfer-download"]')
    expect(download.attributes('download')).toMatch(/\.json$/)
    expect(download.attributes('href')).toMatch(/transferExperiment.*\.json(?:\?.*)?$/)
    expect(wrapper.text()).toContain('已准备，未运行')
    expect(wrapper.text()).toContain('不是独立人类专家实验')
    expect(wrapper.text()).toContain('不是隐藏测试集')
    expect(wrapper.text()).toContain('2 个独立 bug')
    expect(wrapper.findAll('button').some(button => /启动|重新运行|开始实验/.test(button.text()))).toBe(false)
    wrapper.unmount()
  })

  it('compares the references actually provided and keeps unavailable candidate text explicit', async () => {
    const wrapper = mount(TransferExperimentView)
    expect(wrapper.get('.transfer-reference-text').text()).toContain('分别检查集合状态与下标边界')
    const integer = wrapper.findAll('.transfer-candidate').find(button => button.text().includes('分别检查整数格式和业务范围'))!
    await integer.trigger('click')
    expect(integer.attributes('aria-pressed')).toBe('true')
    expect(wrapper.get('.transfer-reference-text').text()).toContain('能够解析为整数并不代表数值符合业务范围')
    await wrapper.get('button[aria-label="查看配置覆盖来源"]').trigger('click')
    expect(wrapper.get('.transfer-candidate:disabled').text()).toContain('未选中，未提供原文')
    expect(wrapper.get('.transfer-reference-text').text()).toContain('分别检查整数格式和业务范围')
    wrapper.unmount()
  })
})
