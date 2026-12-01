import { describe, expect, it } from 'vitest'
import { experiment, groupMetrics } from '../src/features/transferExperiment'

describe('published transfer experiment accounting', () => {
  it('computes all groups from the 18 completed trials', () => {
    expect(experiment.trials).toHaveLength(18)
    expect(groupMetrics().map(row => [row.condition, row.runs, row.passed, row.repairTokensTotal])).toEqual([
      ['none', 6, 6, 207259], ['manual', 6, 6, 221723], ['system', 6, 6, 218221],
    ])
    expect(groupMetrics()[1]!.repairDeltaPercent).toBeCloseTo(6.9787, 3)
    expect(groupMetrics('python-page-window')[1]!.meanRepairTokens).toBeCloseTo(35430.6667, 3)
    expect(groupMetrics('python-config-overlay')[0]!.meanDecisions).toBe(5)
  })

  it('does not turn missing usage into zero or claim a saving', () => {
    const trial = experiment.trials.find(row => row.condition === 'manual')!
    const saved = trial.repairTokens
    try {
      trial.repairTokens = null
      expect(groupMetrics()[1]!.repairTokensTotal).toBeNull()
      expect(groupMetrics()[1]!.meanRepairTokens).toBeNull()
      expect(groupMetrics()[1]!.repairDeltaPercent).toBeNull()
    } finally { trial.repairTokens = saved }
    expect(groupMetrics('unknown').every(row => row.runs === 0 && row.meanRepairTokens === null)).toBe(true)
  })
})
