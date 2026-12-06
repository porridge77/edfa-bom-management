import type { ProjectState, Row } from '../types'

const dataTables = ['materials', 'boms', 'bom_lines', 'production_orders', 'inventory', 'allocations', 'purchase_orders', 'approvals'] as const

function isRow(value: unknown): value is Row {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

/** Invalid input rows stay visible in backend issues; the viewer must still open. */
export function parseState(value: unknown): ProjectState {
  if (!isRow(value) || !isRow(value.report) || !isRow(value.report.metadata) || !isRow(value.report.summary) || !isRow(value.data)) {
    throw new Error('服务器返回的数据结构无效')
  }
  const data = { ...value.data }
  for (const key of dataTables) data[key] = Array.isArray(data[key]) ? data[key].filter(isRow) : []
  return { ...value, data } as unknown as ProjectState
}

export function readSnapshot(): ProjectState | null {
  const snapshot = document.getElementById('snapshot')?.textContent?.trim()
  if (!snapshot || snapshot === 'null') return null
  return parseState(JSON.parse(snapshot))
}

export async function requestState(recompute = false): Promise<ProjectState> {
  const response = await fetch(recompute ? '/api/run' : '/api/state', { method: recompute ? 'POST' : 'GET' })
  const payload: unknown = await response.json()
  if (!response.ok) throw new Error(isRow(payload) && typeof payload.error === 'string' ? payload.error : `请求失败 (${response.status})`)
  return parseState(payload)
}

export function downloadReport(state: ProjectState): void {
  const blob = new Blob([JSON.stringify(state.report, null, 2)], { type: 'application/json;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `EDFA_BOM_report_${state.report.metadata.as_of_date}.json`
  document.body.append(anchor)
  anchor.click()
  anchor.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
