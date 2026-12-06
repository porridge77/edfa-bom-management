<script setup lang="ts">
import { computed } from 'vue'
import { Network, GitBranch, PackageSearch, ClipboardList, ArrowRight, ShieldCheck, Fingerprint, CircleCheck, CircleAlert } from '@lucide/vue'
import type { Category, ProjectState } from '../types'
import DataTable from '../components/DataTable.vue'
import PlanningNotice from '../components/PlanningNotice.vue'
import { orderColumns, previewColumns } from '../lib/columns'
import { displayTime } from '../lib/format'

const props = defineProps<{ state: ProjectState }>()
const emit = defineEmits<{ navigate: [category: Category] }>()
const metrics = [
  { key: 'structure_errors' as const, title: '结构错误', tag: 'STRUCTURE', icon: Network, text: '定位至 BOM 或原始记录', color: 'bg-rose-50 text-rose-500' },
  { key: 'version_conflicts' as const, title: '版本冲突', tag: 'VERSION', icon: GitBranch, text: '覆盖发布区间与组件版本', color: 'bg-violet-50 text-violet-500' },
  { key: 'net_shortages' as const, title: '净缺料', tag: 'SHORTAGE', icon: PackageSearch, text: '种物料 · 按工单统计行数', color: 'bg-orange-50 text-orange-500' },
  { key: 'pending_approvals' as const, title: '待审批项', tag: 'APPROVAL', icon: ClipboardList, text: '项逾期 · 查看责任人', color: 'bg-blue-50 text-blue-500' },
]
const notes = [
  '先扣成品和半成品供应，再展开自制净需求。',
  '库存不跨版本替代；他单预留与安全库存独立保护。',
  '按期确认在途才抵扣，晚到与逾期未收单独列示。',
  '不同物料的数量、米数和克数不作合计。',
]
const snapshot = computed(() => [
  ['数据基准', props.state.report.metadata.as_of_date],
  ['计算覆盖', `${props.state.report.summary.planned_orders} 已计算 / ${props.state.report.summary.blocked_orders} 受阻`],
  ['输入规模', `${props.state.data.materials.length} 项物料 / ${props.state.data.boms.length} 个 BOM`],
  ['运行时间', `${displayTime(props.state.report.metadata.generated_at)} UTC+8`],
])
</script>

<template>
  <div class="space-y-6">
    <PlanningNotice :report="state.report" />
    <div class="grid grid-cols-2 gap-3 xl:grid-cols-4 xl:gap-5">
      <button v-for="metric in metrics" :key="metric.key" type="button" class="group cursor-pointer rounded-xl border border-slate-200/80 bg-white p-5 text-left shadow-xs transition hover:-translate-y-0.5 hover:border-slate-300 hover:shadow-sm focus-visible:ring-2 focus-visible:ring-orange-400 focus-visible:outline-none" @click="emit('navigate', metric.key)">
        <div class="flex items-center justify-between gap-2"><span class="text-xs font-medium text-slate-500">{{ metric.title }}</span><span class="rounded-lg p-2" :class="metric.color"><component :is="metric.icon" :size="17" aria-hidden="true" /></span></div>
        <div class="mt-3 flex items-end justify-between"><span class="text-4xl font-semibold tracking-tight text-slate-900 tabular-nums">{{ state.report.summary[metric.key] }}</span><span class="pb-1 text-[9px] font-medium tracking-widest text-slate-400">{{ metric.tag }}</span></div>
        <p class="mt-3 text-[11px] leading-5 text-slate-400"><template v-if="metric.key === 'net_shortages'">{{ state.report.summary.shortage_materials }} </template><template v-if="metric.key === 'pending_approvals'">{{ state.report.summary.overdue_approvals }} </template>{{ metric.text }}</p>
      </button>
    </div>
    <div class="grid min-w-0 gap-6 2xl:grid-cols-5">
      <div class="min-w-0 2xl:col-span-3">
        <DataTable title="生产工单齐套范围" :rows="state.report.order_status" :columns="orderColumns" subtitle="受阻工单不计入已知缺料" />
        <div class="mt-4 flex flex-wrap gap-5 px-1 text-[11px] text-slate-500"><span class="inline-flex items-center gap-1.5"><CircleCheck :size="14" class="text-emerald-500" />{{ state.report.summary.planned_orders }} 张工单完成计算</span><span class="inline-flex items-center gap-1.5"><CircleAlert :size="14" class="text-amber-500" />{{ state.report.summary.blocked_orders }} 张工单需要处理</span></div>
      </div>
      <div class="min-w-0 space-y-6 2xl:col-span-2">
        <section class="rounded-xl border border-slate-200/80 bg-white shadow-xs">
          <h2 class="flex items-center gap-2 border-b border-slate-100 px-5 py-4 text-sm font-semibold"><ShieldCheck :size="17" class="text-orange-500" />本次检查口径<span class="ml-auto text-[10px] font-normal text-slate-400">{{ state.report.metadata.rule_version }}</span></h2>
          <div class="p-5"><div class="mb-4 flex flex-wrap items-center gap-2"><template v-for="(step, index) in ['指定版本', '资格检查', '供应净额', '逐层展开']" :key="step"><ArrowRight v-if="index" :size="12" class="text-slate-300" aria-hidden="true" /><span class="rounded-md bg-slate-50 px-2.5 py-2 text-[11px] text-slate-600 ring-1 ring-slate-200/70 ring-inset">{{ step }}</span></template></div>
            <ul class="divide-y divide-slate-100"><li v-for="note in notes" :key="note" class="flex gap-2 py-2.5 text-xs leading-6 text-slate-500"><span class="mt-2.5 h-1 w-1 shrink-0 rounded-full bg-orange-400"></span>{{ note }}</li></ul>
          </div>
        </section>
        <section class="rounded-xl border border-slate-200/80 bg-white shadow-xs">
          <h2 class="flex items-center gap-2 border-b border-slate-100 px-5 py-4 text-sm font-semibold"><Fingerprint :size="17" class="text-orange-500" />快照与追溯</h2>
          <dl class="space-y-3 p-5"><div v-for="[label, value] in snapshot" :key="label" class="flex flex-wrap justify-between gap-1 text-xs"><dt class="text-slate-400">{{ label }}</dt><dd class="text-slate-600">{{ value }}</dd></div><div class="border-t border-slate-100 pt-3"><dt class="mb-1 text-[10px] text-slate-400">输入 SHA-256</dt><dd class="font-mono text-[10px] leading-5 break-all text-slate-400">{{ state.report.metadata.input_sha256 }}</dd></div></dl>
        </section>
      </div>
    </div>
    <DataTable title="优先关注的缺料" :rows="state.report.net_shortages.slice(0, 6)" :columns="previewColumns" subtitle="前 6 条 · 完整结果见净缺料计划" />
  </div>
</template>
