import { ref, shallowRef } from 'vue'
import { readSnapshot, requestState } from '../lib/api'
import type { ProjectState } from '../types'

export function useProject() {
  const state = shallowRef<ProjectState | null>(null)
  const loading = ref(true)
  const running = ref(false)
  const offline = ref(false)
  const error = ref('')

  async function load() {
    loading.value = true
    error.value = ''
    try {
      const snapshot = readSnapshot()
      offline.value = snapshot !== null
      state.value = snapshot ?? await requestState()
    } catch (cause) {
      error.value = cause instanceof Error ? cause.message : '数据加载失败'
    } finally { loading.value = false }
  }

  async function recompute() {
    if (offline.value || running.value) return
    running.value = true
    error.value = ''
    try { state.value = await requestState(true) }
    catch (cause) { error.value = cause instanceof Error ? cause.message : '检查失败，已保留上次成功结果' }
    finally { running.value = false }
  }
  return { state, loading, running, offline, error, load, recompute }
}
