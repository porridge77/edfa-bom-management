<script setup lang="ts">
import { computed, ref } from 'vue'
import { Search, ArrowUpDown, Inbox, ChevronLeft, ChevronRight } from '@lucide/vue'
import type { Column, Row } from '../types'
import { formatValue } from '../lib/format'
import StatusBadge from './StatusBadge.vue'

const props = withDefaults(defineProps<{ title: string; rows: Row[]; columns: Column[]; subtitle?: string; note?: string }>(), { subtitle: '', note: '' })
const query = ref('')
const sort = ref('')
const ascending = ref(true)
const page = ref(1)
const pageSize = 20
const filtered = computed(() => {
  const normalized = query.value.trim().toLocaleLowerCase()
  const rows = props.rows.filter(row => Object.values(row).some(value => formatValue(value).toLocaleLowerCase().includes(normalized)))
  if (!sort.value) return rows
  return [...rows].sort((left, right) => {
    const a = left[sort.value], b = right[sort.value]
    const result = typeof a === 'number' && typeof b === 'number' ? a - b : String(a ?? '').localeCompare(String(b ?? ''), 'zh-CN')
    return result * (ascending.value ? 1 : -1)
  })
})
const pages = computed(() => Math.max(1, Math.ceil(filtered.value.length / pageSize)))
const activePage = computed(() => Math.min(page.value, pages.value))
const visible = computed(() => filtered.value.slice((activePage.value - 1) * pageSize, activePage.value * pageSize))
function sortBy(column: Column) {
  ascending.value = sort.value === column.key ? !ascending.value : true
  sort.value = column.key
  page.value = 1
}
function cellText(row: Row, column: Column) {
  return column.type === 'percent' ? `${formatValue(Number(row[column.key]) * 100)}%` : formatValue(row[column.key])
}
</script>

<template>
  <section class="min-w-0 overflow-hidden rounded-xl border border-slate-200/80 bg-white shadow-xs">
    <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-5 py-4">
      <h2 class="text-sm font-semibold text-slate-900">{{ title }}</h2>
      <span class="text-[11px] text-slate-500">{{ subtitle || `${rows.length} 条记录` }}</span>
    </div>
    <div class="flex flex-wrap items-center gap-3 border-b border-slate-100 px-5 py-3">
      <slot name="controls" />
      <label class="relative block w-full sm:w-64">
        <Search :size="15" class="pointer-events-none absolute top-2.5 left-3 text-slate-400" aria-hidden="true" />
        <input v-model="query" type="search" :aria-label="`搜索${title}`" placeholder="搜索编号、物料或说明…" class="w-full rounded-lg border border-slate-200 bg-slate-50/50 py-2 pr-3 pl-9 text-xs outline-none placeholder:text-slate-400 focus:border-orange-400 focus:ring-2 focus:ring-orange-100" @input="page = 1">
      </label>
      <span class="ml-auto text-[11px] whitespace-nowrap text-slate-400" aria-live="polite">匹配 {{ filtered.length }} / {{ rows.length }}</span>
    </div>
    <p v-if="note" class="border-b border-slate-100 bg-slate-50/70 px-5 py-3 text-xs leading-6 text-slate-500">{{ note }}</p>
    <div class="max-h-[580px] overflow-auto">
      <table class="w-full border-collapse text-left text-xs">
        <thead class="sticky top-0 z-10 bg-slate-50">
          <tr>
            <th v-for="column in columns" :key="column.key" class="border-b border-slate-200 px-4 py-3 font-medium whitespace-nowrap text-slate-500" :class="column.type === 'number' ? 'text-right' : ''" :aria-sort="sort === column.key ? ascending ? 'ascending' : 'descending' : 'none'">
              <button type="button" class="inline-flex cursor-pointer items-center gap-1.5 rounded-sm outline-none hover:text-slate-900 focus-visible:ring-2 focus-visible:ring-orange-400" @click="sortBy(column)">
                {{ column.label }}<ArrowUpDown :size="11" :class="sort === column.key ? 'text-orange-500' : 'text-slate-300'" aria-hidden="true" />
              </button>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, index) in visible" :key="index" class="border-b border-slate-100 last:border-0 hover:bg-slate-50/70">
            <td v-for="column in columns" :key="column.key" class="px-4 py-3.5 align-top leading-5" :class="[
              column.type === 'description' ? 'min-w-64 max-w-md break-words whitespace-normal' : 'whitespace-nowrap',
              column.type === 'code' ? 'font-mono text-[11px] text-slate-600' : '',
              column.type === 'number' ? 'text-right tabular-nums' : '',
              ['shortage_qty', 'overdue_days'].includes(column.key) && Number(row[column.key]) > 0 ? 'font-semibold text-rose-600' : '',
            ]">
              <StatusBadge v-if="column.type === 'status'" :value="row[column.key]" :label="column.labels?.[String(row[column.key])]" />
              <StatusBadge v-else-if="column.type === 'boolean'" :value="row[column.key] ? 'WARNING' : 'NEUTRAL'" :label="row[column.key] ? '是' : '否'" />
              <template v-else>{{ cellText(row, column) }}</template>
            </td>
          </tr>
          <tr v-if="!visible.length"><td :colspan="columns.length" class="py-12 text-center text-slate-400"><Inbox :size="25" class="mx-auto mb-2 text-slate-300" aria-hidden="true" />{{ rows.length ? '没有匹配的记录' : '当前无记录' }}</td></tr>
        </tbody>
      </table>
    </div>
    <div v-if="filtered.length > pageSize" class="flex items-center justify-between border-t border-slate-100 px-5 py-3 text-xs text-slate-500">
      <span>第 {{ activePage }} / {{ pages }} 页 · 每页 {{ pageSize }} 条</span>
      <div class="flex gap-2">
        <button type="button" aria-label="上一页" :disabled="activePage <= 1" class="cursor-pointer rounded-md border border-slate-200 p-1.5 hover:bg-slate-50 disabled:cursor-default disabled:opacity-30" @click="page = activePage - 1"><ChevronLeft :size="14" /></button>
        <button type="button" aria-label="下一页" :disabled="activePage >= pages" class="cursor-pointer rounded-md border border-slate-200 p-1.5 hover:bg-slate-50 disabled:cursor-default disabled:opacity-30" @click="page = activePage + 1"><ChevronRight :size="14" /></button>
      </div>
    </div>
  </section>
</template>
