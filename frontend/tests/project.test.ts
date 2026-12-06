import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import { readSnapshot, parseState } from '../src/lib/api'
import { useProject } from '../src/composables/useProject'
import App from '../src/App.vue'
import { createState } from './fixtures'

afterEach(() => { document.getElementById('snapshot')?.remove(); vi.unstubAllGlobals() })
function snapshot() {
  const element = document.createElement('script')
  element.id = 'snapshot'
  element.type = 'application/json'
  element.textContent = JSON.stringify(createState())
  document.head.append(element)
}

describe('project API and modes', () => {
  it('uses an embedded snapshot without making network requests', async () => {
    snapshot()
    const fetch = vi.fn()
    vi.stubGlobal('fetch', fetch)
    const project = useProject()
    await project.load()
    await project.recompute()
    expect(project.offline.value).toBe(true)
    expect(project.state.value?.report.summary.net_shortages).toBe(2)
    expect(fetch).not.toHaveBeenCalled()
  })
  it('loads online state and retains the last good result when recomputation fails', async () => {
    const fetch = vi.fn().mockResolvedValueOnce(new Response(JSON.stringify(createState()))).mockResolvedValueOnce(new Response(JSON.stringify({ error: '输入文件错误' }), { status: 422 }))
    vi.stubGlobal('fetch', fetch)
    const project = useProject()
    await project.load()
    const before = project.state.value
    await project.recompute()
    expect(fetch).toHaveBeenLastCalledWith('/api/run', { method: 'POST' })
    expect(project.state.value).toBe(before)
    expect(project.error.value).toBe('输入文件错误')
    expect(project.running.value).toBe(false)
  })
  it('rejects malformed responses but tolerates invalid source tables for issue viewing', () => {
    expect(() => parseState({ error: 'bad' })).toThrow('数据结构无效')
    const state = createState()
    const parsed = parseState({ ...state, data: { ...state.data, materials: null, inventory: [null, { lot_id: 'A' }] } })
    expect(parsed.data.materials).toEqual([])
    expect(parsed.data.inventory).toEqual([{ lot_id: 'A' }])
    expect(readSnapshot()).toBeNull()
  })
  it('navigates the Vue app and disables recomputation in offline mode', async () => {
    snapshot()
    vi.stubGlobal('scrollTo', vi.fn())
    const view = mount(App)
    await flushPromises()
    expect(view.get('h1').text()).toBe('生产齐套与 BOM 检查')
    const run = view.findAll('button').find(button => button.text() === '离线快照')!
    expect(run.attributes('disabled')).toBeDefined()
    const nav = view.findAll('nav button').find(button => button.text().includes('审批待办'))!
    await nav.trigger('click')
    expect(view.get('h1').text()).toBe('审批待办')
    expect(view.get('tbody').text()).toContain('APR-001')
    view.unmount()
  })
})
