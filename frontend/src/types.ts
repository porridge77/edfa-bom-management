export type Row = Record<string, unknown>
export type Page = 'overview' | 'issues' | 'shortages' | 'approvals' | 'data' | 'supply' | 'rules'
export type Category = 'structure_errors' | 'version_conflicts' | 'net_shortages' | 'pending_approvals'
export type ColumnType = 'text' | 'code' | 'number' | 'status' | 'boolean' | 'percent' | 'description'
export interface Column { key: string; label: string; type?: ColumnType; labels?: Record<string, string> }

export interface Material extends Row {
  material_id: string
  name: string
  make_buy: 'MAKE' | 'BUY'
  released_revisions: string[]
}
export interface Bom extends Row {
  bom_id: string
  material_id: string
  revision: string
  status: string
  effective_from: string
  effective_to: string | null
}
export interface BomLine extends Row {
  line_id: string
  bom_id: string
  position: number
  component_id: string
  component_revision: string
  qty_per: number
  uom: string
  scrap_rate: number
}
export interface Rule extends Row { id: string; name: string; severity: string; description: string }
export interface OrderStatus extends Row { order_id: string; status: 'PLANNED' | 'BLOCKED' | 'SKIPPED'; reason: string }
export interface Metadata {
  company: string
  as_of_date: string
  generated_at: string
  rule_version: string
  input_sha256: string
  planning_status: 'INPUT_INVALID' | 'PARTIAL' | 'COMPLETE'
  planning_note: string
  assumptions: string[]
}
export interface Summary extends Record<Category, number> {
  planned_orders: number
  blocked_orders: number
  skipped_orders: number
  shortage_materials: number
  overdue_approvals: number
}
export interface BomReport {
  metadata: Metadata
  summary: Summary
  structure_errors: Row[]
  version_conflicts: Row[]
  net_shortages: Row[]
  pending_approvals: Row[]
  order_status: OrderStatus[]
  mrp_details: Row[]
  supply_ledger: Row[]
  supply_snapshot: Row[]
  excluded_supply: Row[]
}
export interface ProjectData {
  materials: Material[]
  boms: Bom[]
  bom_lines: BomLine[]
  production_orders: Row[]
  inventory: Row[]
  allocations: Row[]
  purchase_orders: Row[]
  approvals: Row[]
}
export interface ProjectState { report: BomReport; data: ProjectData; rules: Rule[] }
