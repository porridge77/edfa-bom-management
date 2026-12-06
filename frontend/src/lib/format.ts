export const statusLabels: Record<string, string> = {
  PLANNED: '已计算', BLOCKED: '受阻', SKIPPED: '已跳过', ACTIVE: '有效',
  PENDING: '待审批', APPROVED: '已批准', REJECTED: '已驳回', RELEASED: '已发布',
  DRAFT: '草稿', OBSOLETE: '已停用', AVAILABLE: '可用', QUALITY_HOLD: '质检中',
  CONFIRMED: '已确认', PENDING_APPROVAL: '待审批', CANCELLED: '已取消', CLOSED: '已关闭',
  MISSING: '待补提', MAKE: '自制', BUY: '采购', INVENTORY: '共享现货', RESERVED: '本单预留',
  PO: '采购在途', ERROR: '错误', WARNING: '关注', COMPLETE: '计算完整', PARTIAL: '部分计划',
  INPUT_INVALID: '输入无效',
}

export function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  if (Array.isArray(value)) return value.map(formatValue).join(' / ')
  if (typeof value === 'boolean') return value ? '是' : '否'
  if (typeof value === 'number') return value.toLocaleString('zh-CN', { maximumFractionDigits: 6 })
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

export function displayTime(value: string): string {
  const time = new Date(value)
  return Number.isNaN(time.getTime()) ? value : time.toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false })
}
