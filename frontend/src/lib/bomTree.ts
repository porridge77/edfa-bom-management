import type { Bom, ProjectData } from '../types'

export interface TreeNode { key: string; label: string; warning: string; children: TreeNode[] }

export function buildBomTree(bom: Bom, data: ProjectData, asOf: string, seen: string[] = [], depth = 0): TreeNode {
  const key = `${bom.material_id}@${bom.revision}`
  const root: TreeNode = { key: bom.bom_id, label: `${key} · ${bom.bom_id}`, warning: '', children: [] }
  const path = [...seen, key]
  root.children = data.bom_lines.filter(line => line.bom_id === bom.bom_id).sort((a, b) => a.position - b.position).map(line => {
    const component = `${line.component_id}@${line.component_revision}`
    const material = data.materials.find(item => item.material_id === line.component_id)
    const node: TreeNode = { key: line.line_id, label: `${String(line.position).padStart(3, '0')} · ${component} · ${material?.name ?? '[物料缺失]'} × ${line.qty_per} ${line.uom} / 损耗 ${Number((line.scrap_rate * 100).toFixed(6))}%`, warning: '', children: [] }
    if (!material) node.warning = '物料缺失'
    if (path.includes(component)) node.warning = '循环引用，已停止'
    else if (material?.make_buy === 'MAKE') {
      const matches = data.boms.filter(candidate => candidate.material_id === line.component_id && candidate.revision === line.component_revision && candidate.status === 'RELEASED' && candidate.effective_from <= asOf && (!candidate.effective_to || candidate.effective_to >= asOf))
      if (depth >= 20) node.warning = '预览仅展示前20层'
      else if (matches.length !== 1) node.warning = `快照日有效 BOM：${matches.length} 个`
      else node.children = [buildBomTree(matches[0], data, asOf, path, depth + 1)]
    }
    return node
  })
  return root
}
