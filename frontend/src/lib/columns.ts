import type { Column, ColumnType } from '../types'

const c = (key: string, label: string, type: ColumnType = 'text', labels?: Record<string, string>): Column => ({ key, label, type, labels })
export const issueColumns = [c('rule_id', '规则', 'code'), c('entity_type', '对象类型'), c('entity_id', '对象编号', 'code'), c('detail', '问题说明', 'description'), c('suggestion', '处理建议', 'description')]
export const orderColumns = [c('order_id', '工单', 'code'), c('material_id', '产品', 'code'), c('quantity', '订单数量', 'number'), c('due_date', '齐套日期'), c('status', '计算状态', 'status'), c('reason', '说明', 'description')]
export const shortageColumns = [
  c('order_id', '工单', 'code'), c('material_id', '物料', 'code'), c('name', '名称', 'description'), c('revision', '版本'), c('uom', '单位'), c('due_date', '需求日'),
  c('gross_qty', '毛需求', 'number'), c('reserved_qty', '本单预留', 'number'), c('inventory_qty', '共享现货', 'number'), c('po_qty', '按期在途', 'number'),
  c('shortage_qty', '净缺料', 'number'), c('late_po_qty', '未分配晚到量¹', 'number'), c('suggested_order_date', '建议下单日'), c('expedite_required', '需加急', 'boolean'), c('action', '建议', 'description'),
]
export const detailColumns = [
  c('order_id', '工单', 'code'), c('material_id', '物料', 'code'), c('name', '名称', 'description'), c('revision', '版本'), c('uom', '单位'), c('make_buy', '来源', 'status'),
  c('level', '层级', 'number'), c('gross_qty', '毛需求', 'number'), c('reserved_qty', '本单预留', 'number'), c('inventory_qty', '共享现货', 'number'), c('po_qty', '按期在途', 'number'),
  c('planned_make_qty', '计划自制', 'number'), c('shortage_qty', '采购缺口', 'number'), c('path', '展开路径', 'description'),
]
export const approvalColumns = [c('approval_id', '审批单', 'code'), c('entity_type', '对象类型'), c('entity_id', '对象编号', 'code'), c('owner', '责任人'), c('status', '状态', 'status'), c('due_date', '截止日期'), c('overdue', '已逾期', 'boolean'), c('overdue_days', '逾期天数', 'number'), c('reason', '审批事由', 'description'), c('action', '下一步', 'description')]
export const ruleColumns = [c('id', '规则编号', 'code'), c('name', '检查项'), c('severity', '等级', 'status'), c('description', '固定口径', 'description')]
export const previewColumns = [c('order_id', '工单', 'code'), c('material_id', '物料', 'code'), c('name', '物料名称', 'description'), c('shortage_qty', '净缺料', 'number'), c('uom', '单位'), c('due_date', '齐套日期'), c('action', '建议', 'description')]
export const tableColumns: Record<string, Column[]> = {
  boms: [c('bom_id', 'BOM 编号', 'code'), c('material_id', '父件', 'code'), c('revision', '版本'), c('status', '状态', 'status'), c('effective_from', '生效日'), c('effective_to', '失效日'), c('owner', '负责人')],
  bom_lines: [c('line_id', '行号', 'code'), c('bom_id', '所属 BOM', 'code'), c('position', '位号', 'number'), c('component_id', '子件', 'code'), c('component_revision', '子件版本'), c('qty_per', '单耗', 'number'), c('uom', '单位'), c('scrap_rate', '损耗率', 'percent')],
  materials: [c('material_id', '物料编码', 'code'), c('name', '名称', 'description'), c('category', '类别'), c('uom', '单位'), c('make_buy', '来源', 'status'), c('status', '状态', 'status', { ACTIVE: '已准入' }), c('released_revisions', '已发布版本'), c('safety_stock_qty', '安全库存', 'number'), c('lead_time_days', '采购提前期 / 天', 'number'), c('supplier', '供应来源', 'description')],
  production_orders: [c('order_id', '工单', 'code'), c('material_id', '产品', 'code'), c('revision', '指定版本'), c('quantity', '数量', 'number'), c('due_date', '齐套日期'), c('priority', '优先级', 'number'), c('status', '状态', 'status'), c('customer', '客户', 'description')],
  inventory: [c('lot_id', '批次', 'code'), c('material_id', '物料', 'code'), c('revision', '版本'), c('quantity', '现存量', 'number'), c('uom', '单位'), c('status', '状态', 'status', { BLOCKED: '冻结' }), c('warehouse', '仓库'), c('received_date', '入库日')],
  allocations: [c('allocation_id', '预留单', 'code'), c('lot_id', '库存批次', 'code'), c('order_id', '占用工单', 'code'), c('quantity', '数量', 'number'), c('status', '状态', 'status', { RELEASED: '已解除' })],
  purchase_orders: [c('po_line_id', '采购行', 'code'), c('material_id', '物料', 'code'), c('revision', '版本'), c('ordered_qty', '订购量', 'number'), c('received_qty', '已收量', 'number'), c('cancelled_qty', '取消量', 'number'), c('uom', '单位'), c('expected_date', '预计到货'), c('status', '状态', 'status'), c('supplier', '供应商', 'description')],
  supply_ledger: [c('order_id', '消耗工单', 'code'), c('material_id', '物料', 'code'), c('revision', '版本'), c('source_type', '供应类型', 'status'), c('source_id', '供应凭据', 'code'), c('quantity', '分配数量', 'number'), c('available_date', '可用日期'), c('due_date', '需求日期')],
  supply_snapshot: [c('lot_id', '库存批次', 'code'), c('material_id', '物料', 'code'), c('revision', '版本'), c('on_hand_qty', '快照现存', 'number'), c('reserved_qty', '有效预留', 'number'), c('safety_protected_qty', '安全保护', 'number'), c('free_qty', '初始可共享', 'number'), c('uom', '单位')],
  excluded_supply: [c('source_type', '供应类型', 'status'), c('source_id', '供应凭据', 'code'), c('material_id', '物料', 'code'), c('quantity', '隔离数量', 'number'), c('reason', '排除原因', 'description')],
}
