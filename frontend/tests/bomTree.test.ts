import { describe, expect, it } from 'vitest'
import { buildBomTree } from '../src/lib/bomTree'
import { createState } from './fixtures'

describe('BOM tree', () => {
  it('includes material names, quantities and units', () => {
    const { data } = createState()
    expect(buildBomTree(data.boms[0], data, '2026-12-06').children[0].label).toContain('泵浦 × 1 EA')
  })
  it('stops cycles instead of recurring indefinitely', () => {
    const { data } = createState()
    data.bom_lines[0].component_id = 'EDFA-20'
    data.bom_lines[0].component_revision = 'B'
    const node = buildBomTree(data.boms[0], data, '2026-12-06').children[0]
    expect(node.warning).toContain('循环引用')
    expect(node.children).toHaveLength(0)
  })
  it('marks missing materials and ambiguous assembly versions', () => {
    const { data } = createState()
    data.bom_lines[0].component_id = 'MISSING'
    expect(buildBomTree(data.boms[0], data, '2026-12-06').children[0].warning).toBe('物料缺失')
    data.bom_lines[0].component_id = 'PUMP-300'
    data.materials[1].make_buy = 'MAKE'
    expect(buildBomTree(data.boms[0], data, '2026-12-06').children[0].warning).toContain('0 个')
  })
})
