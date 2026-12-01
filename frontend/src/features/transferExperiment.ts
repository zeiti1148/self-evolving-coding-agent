import snapshot from '../data/transferExperiment.json'

export type TransferCondition = 'none' | 'manual' | 'system'
export interface TransferReference {
  id: string; title: string; rootCause: string; solution: string
  applicability: string[]; constraints: string[]; sha256: string
}
export interface TransferCase {
  id: string; label: string; description: string
  baseline: { targetFailed: number; regressionPassed: number }
  manualReferenceId: string; systemReferenceId: string
  candidates: { id: string; title: string; score: number }[]
  references: TransferReference[]
}
export interface TransferTrial {
  id: string; caseId: string; condition: TransferCondition; repetition: number; outcome: string
  repairTokens: number | null; extractionTokens: number | null; decisions: number | null; elapsedMs: number | null
  referenceId: string | null; injectedRequests: number; referenceVerified: boolean
  tests: { targetPassed: number; targetTotal: number; regressionPassed: number; regressionTotal: number }
  testCases: { name: string; outcome: 'passed' | 'failed' | 'skipped' | 'error'; category: 'target' | 'regression' }[]
  changedFiles: string[]; patch: string; checks: { originalUnchanged: boolean; protectedUnchanged: boolean }
}
export interface TransferExperiment {
  schemaVersion: 1
  study: { id: string; title: string; finishedAt: string; model: string; maxDecisions: number
    repetitions: number; manualSelector: 'assistant_proxy'; independentTasks: number
    reportSha256: string; referenceSha256: string; preregistrationSha256: string }
  cases: TransferCase[]; trials: TransferTrial[]
  followup: { status: 'prepared'; label: string; targetFailed: number; regressionPassed: number; plannedTrials: number }
  limitations: string[]; sources: { title: string; url: string }[]
}

// Exported by scripts/export_transfer_dashboard.py from completed, independently
// verified runs. This bundled evidence is available without a running backend.
export const experiment = snapshot as TransferExperiment
export const conditions: { id: TransferCondition; label: string }[] = [
  { id: 'none', label: '无经验' }, { id: 'manual', label: '助手预选' }, { id: 'system', label: '系统选择' },
]

function completeTotal(values: (number | null)[]): number | null {
  return values.length && values.every(value => typeof value === 'number' && Number.isFinite(value))
    ? (values as number[]).reduce((sum, value) => sum + value, 0) : null
}

function completeMean(values: (number | null)[]): number | null {
  const total = completeTotal(values)
  return total === null ? null : total / values.length
}

export function groupMetrics(caseId?: string) {
  const trials = experiment.trials.filter(row => !caseId || row.caseId === caseId)
  const baseline = completeMean(trials.filter(row => row.condition === 'none').map(row => row.repairTokens))
  return conditions.map(({ id: condition }) => {
    const group = trials.filter(row => row.condition === condition)
    const meanRepairTokens = completeMean(group.map(row => row.repairTokens))
    return { condition, runs: group.length, passed: group.filter(row => row.outcome === 'passed').length,
      repairTokensTotal: completeTotal(group.map(row => row.repairTokens)), meanRepairTokens,
      meanExtractionTokens: completeMean(group.map(row => row.extractionTokens)),
      meanDecisions: completeMean(group.map(row => row.decisions)),
      meanSeconds: completeMean(group.map(row => row.elapsedMs === null ? null : row.elapsedMs / 1000)),
      repairDeltaPercent: meanRepairTokens !== null && baseline !== null && baseline > 0
        ? (meanRepairTokens / baseline - 1) * 100 : null,
    }
  })
}
