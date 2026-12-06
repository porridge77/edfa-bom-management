import type { ProjectState } from '../src/types'

export function createState(): ProjectState {
  return {
    report: {
      metadata: { company: '模拟企业', as_of_date: '2026-12-06', generated_at: '2026-12-06T00:00:00Z', rule_version: 'EDFA-1.0', input_sha256: 'fixture', planning_status: 'PARTIAL', planning_note: '受阻工单未计入缺料', assumptions: ['全部数据为模拟'] },
      summary: { structure_errors: 1, version_conflicts: 1, net_shortages: 2, pending_approvals: 1, planned_orders: 1, blocked_orders: 1, skipped_orders: 0, shortage_materials: 2, overdue_approvals: 1 },
      structure_errors: [{ rule_id: 'S005', entity_id: 'B20-C', detail: '循环引用', suggestion: '修复结构' }],
      version_conflicts: [{ rule_id: 'V001', entity_id: 'B23-B', detail: '生效区间重叠' }],
      net_shortages: [{ order_id: 'WO-001', material_id: 'PUMP-300', name: '300mW泵浦', shortage_qty: 4, uom: 'EA' }, { order_id: 'WO-002', material_id: 'PUMP-500', name: '500mW泵浦', shortage_qty: 18, uom: 'EA' }],
      pending_approvals: [{ approval_id: 'APR-001', entity_id: 'B20-C', owner: '工艺主管', status: 'PENDING', overdue: true, overdue_days: 1 }],
      order_status: [{ order_id: 'WO-001', status: 'PLANNED', reason: '已计算' }, { order_id: 'WO-002', status: 'BLOCKED', reason: '版本冲突' }],
      mrp_details: [], supply_ledger: [], supply_snapshot: [], excluded_supply: [],
    },
    data: {
      materials: [{ material_id: 'EDFA-20', name: '放大器', make_buy: 'MAKE', released_revisions: ['B', 'C'] }, { material_id: 'PUMP-300', name: '泵浦', make_buy: 'BUY', released_revisions: ['A'] }],
      boms: [{ bom_id: 'B20-B', material_id: 'EDFA-20', revision: 'B', status: 'RELEASED', effective_from: '2026-01-01', effective_to: null }],
      bom_lines: [{ line_id: 'L1', bom_id: 'B20-B', position: 10, component_id: 'PUMP-300', component_revision: 'A', qty_per: 1, uom: 'EA', scrap_rate: 0 }],
      inventory: [], allocations: [], purchase_orders: [], production_orders: [], approvals: [],
    },
    rules: [{ id: 'S005', name: '无循环', severity: 'ERROR', description: '检测循环' }],
  }
}
