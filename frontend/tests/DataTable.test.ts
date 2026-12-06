import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import DataTable from '../src/components/DataTable.vue'

describe('DataTable', () => {
  const columns = [{ key: 'material_id', label: '物料' }, { key: 'shortage_qty', label: '缺料', type: 'number' as const }]
  const rows = [{ material_id: 'PUMP-300', shortage_qty: 4 }, { material_id: 'PUMP-500', shortage_qty: 18 }, { material_id: 'MCU', shortage_qty: 7 }]

  it('filters records and reports the matched count', async () => {
    const view = mount(DataTable, { props: { title: '缺料', columns, rows } })
    await view.get('input').setValue('PUMP-500')
    expect(view.findAll('tbody tr')).toHaveLength(1)
    expect(view.get('tbody').text()).toContain('18')
    expect(view.text()).toContain('匹配 1 / 3')
  })
  it('sorts numbers numerically in both directions without changing input order', async () => {
    const view = mount(DataTable, { props: { title: '缺料', columns, rows } })
    await view.findAll('th button')[1].trigger('click')
    expect(view.findAll('tbody tr').map(row => row.findAll('td')[1].text())).toEqual(['4', '7', '18'])
    await view.findAll('th button')[1].trigger('click')
    expect(view.findAll('tbody tr')[0].text()).toContain('18')
    expect(rows[0].material_id).toBe('PUMP-300')
  })
  it('paginates longer tables and resets the page when searching', async () => {
    const view = mount(DataTable, { props: { title: '批次', columns, rows: Array.from({ length: 25 }, (_, index) => ({ material_id: `LOT-${index}`, shortage_qty: index })) } })
    expect(view.findAll('tbody tr')).toHaveLength(20)
    await view.get('button[aria-label="下一页"]').trigger('click')
    expect(view.findAll('tbody tr')).toHaveLength(5)
    await view.get('input').setValue('LOT-1')
    expect(view.findAll('tbody tr')).toHaveLength(11)
    expect(view.text()).toContain('匹配 11 / 25')
  })
  it('shows an explicit empty result and escapes untrusted labels', async () => {
    const view = mount(DataTable, { props: { title: '检查', columns, rows: [{ material_id: '<img src=x onerror=alert(1)>', shortage_qty: 0 }] } })
    expect(view.find('tbody img').exists()).toBe(false)
    expect(view.text()).toContain('<img src=x')
    await view.get('input').setValue('no-match')
    expect(view.text()).toContain('没有匹配的记录')
  })
})
