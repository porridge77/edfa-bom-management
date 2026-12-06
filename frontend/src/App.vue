<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Atom, LayoutDashboard, Network, PackageSearch, ClipboardList, Boxes, ArrowLeftRight, ShieldCheck, RefreshCw, Download, ChevronRight, TriangleAlert, LoaderCircle, Circle, CodeXml } from '@lucide/vue'
import { useProject } from './composables/useProject'
import { downloadReport } from './lib/api'
import { approvalColumns, detailColumns, issueColumns, orderColumns, ruleColumns, shortageColumns, tableColumns } from './lib/columns'
import type { Category, Page, ProjectData, Row } from './types'
import DataTable from './components/DataTable.vue'
import StatusBadge from './components/StatusBadge.vue'
import PlanningNotice from './components/PlanningNotice.vue'
import BomTree from './components/BomTree.vue'
import OverviewView from './views/OverviewView.vue'

const { state, loading, running, offline, error, load, recompute } = useProject()
const page = ref<Page>('overview')
const issueGroup = ref<'structure_errors' | 'version_conflicts'>('structure_errors')
const mrpView = ref<'net_shortages' | 'mrp_details'>('net_shortages')
const dataset = ref<keyof ProjectData>('boms')
const supplyView = ref('inventory')
const navs = [
  { id: 'overview' as const, icon: LayoutDashboard, label: '工作台总览' },
  { id: 'issues' as const, icon: Network, label: '结构与版本' },
  { id: 'shortages' as const, icon: PackageSearch, label: '净缺料计划' },
  { id: 'approvals' as const, icon: ClipboardList, label: '审批待办' },
  { id: 'data' as const, icon: Boxes, label: 'BOM 与主数据' },
  { id: 'supply' as const, icon: ArrowLeftRight, label: '供应与分配' },
  { id: 'rules' as const, icon: ShieldCheck, label: '固定检查规则' },
]
const descriptions: Record<Page, [string, string]> = {
  overview: ['生产齐套与 BOM 检查', '从产品结构到可用供应，定位每一项制造阻塞。'],
  issues: ['结构错误与版本冲突', '固定规则保留异常原始位置；受影响工单停止展开。'],
  shortages: ['已知净缺料计划', '按需求日期与工单优先级消耗供应，追溯每笔现货与在途。'],
  approvals: ['审批待办', '查看责任人、截止日期和业务对象，优先处理逾期记录。'],
  data: ['产品结构与物料主数据', '多层 BOM、版本、单耗与损耗率，一处查看输入快照。'],
  supply: ['库存、采购与分配', '现货资格、他单预留与采购时点决定本次可用供应。'],
  rules: ['固定检查规则', '规则由 Python 引擎实现；每次结果带输入指纹与规则版本。'],
}
const dataOptions = [{ value: 'boms', label: 'BOM 头' }, { value: 'bom_lines', label: 'BOM 明细' }, { value: 'materials', label: '物料主数据' }, { value: 'production_orders', label: '生产工单' }]
const supplyOptions = [{ value: 'inventory', label: '原始库存' }, { value: 'allocations', label: '预留台账' }, { value: 'purchase_orders', label: '采购在途' }, { value: 'supply_snapshot', label: '库存可用量桥接' }, { value: 'supply_ledger', label: '本次实际分配' }, { value: 'excluded_supply', label: '排除的供应' }]
const issueTitle = computed(() => issueGroup.value === 'structure_errors' ? '结构错误' : '版本冲突')
const dataRows = computed(() => state.value?.data[dataset.value] ?? [])
const supplyRows = computed<Row[]>(() => {
  if (!state.value) return []
  const tables: Record<string, Row[]> = { ...state.value.data, supply_snapshot: state.value.report.supply_snapshot, supply_ledger: state.value.report.supply_ledger, excluded_supply: state.value.report.excluded_supply }
  return tables[supplyView.value] ?? []
})
function navigate(target: Page) { page.value = target; window.scrollTo({ top: 0, behavior: 'smooth' }) }
function openCategory(category: Category) {
  if (category === 'structure_errors' || category === 'version_conflicts') { issueGroup.value = category; navigate('issues') }
  else navigate(category === 'net_shortages' ? 'shortages' : 'approvals')
}
onMounted(load)
</script>

<template>
  <div class="min-h-screen">
    <aside class="bg-slate-900 px-4 py-5 text-slate-200 lg:fixed lg:inset-y-0 lg:left-0 lg:flex lg:w-60 lg:flex-col lg:px-5 lg:py-8 print:hidden">
      <div class="flex items-center gap-3 px-2"><span class="flex size-11 shrink-0 items-center justify-center rounded-xl bg-orange-500 text-white shadow-lg shadow-orange-950/20"><Atom :size="27" :stroke-width="1.7" aria-hidden="true" /></span><div><p class="text-lg font-semibold tracking-wide text-white">A-NET</p><p class="mt-0.5 text-[8px] font-medium tracking-[0.18em] text-slate-400">EDFA MANUFACTURING</p></div></div>
      <p class="mt-9 mb-4 hidden px-3 text-[10px] tracking-wider text-slate-500 lg:block">制造协同 / BOM 管理</p>
      <nav class="mt-5 flex gap-1 overflow-x-auto pb-1 lg:mt-0 lg:block lg:space-y-1.5 lg:overflow-visible" aria-label="主导航">
        <button v-for="nav in navs" :key="nav.id" type="button" class="flex shrink-0 cursor-pointer items-center gap-3 rounded-lg px-3.5 py-3 text-xs whitespace-nowrap outline-none transition focus-visible:ring-2 focus-visible:ring-orange-300 lg:w-full lg:text-[13px]" :class="page === nav.id ? 'bg-slate-700/70 text-white ring-1 ring-white/5 ring-inset' : 'text-slate-400 hover:bg-slate-800 hover:text-slate-200'" :aria-current="page === nav.id ? 'page' : undefined" @click="navigate(nav.id)">
          <component :is="nav.icon" :size="17" :class="page === nav.id ? 'text-orange-400' : 'text-slate-500'" aria-hidden="true" /><span>{{ nav.label }}</span>
          <span v-if="state && nav.id === 'issues'" class="ml-auto hidden rounded bg-slate-600/70 px-1.5 text-[10px] leading-5 text-slate-300 lg:block">{{ state.report.summary.structure_errors + state.report.summary.version_conflicts }}</span>
          <span v-if="state && nav.id === 'approvals'" class="ml-auto hidden rounded bg-slate-600/70 px-1.5 text-[10px] leading-5 text-slate-300 lg:block">{{ state.report.summary.pending_approvals }}</span>
        </button>
      </nav>
      <div class="mt-auto hidden border-t border-slate-700/70 px-2 pt-5 lg:block"><p class="flex items-center gap-2 text-[11px] text-slate-300"><Circle :size="6" class="fill-orange-400 text-orange-400" aria-hidden="true" />模拟演示环境</p><p class="mt-2 text-[10px] leading-5 text-slate-500">虚构物料与业务数据<br>固定规则 · 可追溯计算</p><p v-if="state" class="mt-2 text-[9px] text-slate-500">{{ state.report.metadata.rule_version }} / {{ state.report.metadata.as_of_date }}</p></div>
    </aside>

    <main class="min-w-0 px-4 pb-6 sm:px-7 lg:ml-60 lg:px-9 xl:px-10 print:m-0 print:p-0">
      <header class="flex min-h-18 items-center justify-between gap-3 border-b border-slate-200/80 py-4 print:hidden"><div class="flex items-center gap-3 text-[11px] text-slate-400"><span>制造管理</span><ChevronRight :size="12" aria-hidden="true" /><span class="text-slate-500">BOM 工作台</span></div><span class="rounded-md bg-slate-100 px-2.5 py-1 text-[10px] whitespace-nowrap text-slate-500">{{ offline ? '离线报告' : '本地工作台' }}<template v-if="state"> · {{ state.report.metadata.as_of_date }}</template></span></header>
      <div class="my-7 flex flex-wrap items-center justify-between gap-5 lg:my-8"><div><p class="text-[9px] font-semibold tracking-[0.2em] text-orange-500">MATERIAL PLANNING & CONTROL</p><h1 class="mt-2 text-2xl font-semibold tracking-tight text-slate-900 lg:text-[28px]">{{ descriptions[page][0] }}</h1><p class="mt-2 text-xs leading-6 text-slate-500">{{ descriptions[page][1] }}</p></div><div class="flex flex-wrap gap-2 print:hidden">
        <button type="button" :disabled="!state" class="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-medium text-slate-600 shadow-xs outline-none hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-orange-300 disabled:opacity-50" @click="state && downloadReport(state)"><Download :size="14" aria-hidden="true" />导出完整 JSON</button>
        <button type="button" :disabled="offline || running || loading" :title="offline ? '运行 start.bat 开启可重算的本地工作台' : '重新读取输入数据并执行固定规则'" class="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-orange-500 px-3.5 py-2.5 text-xs font-medium text-white shadow-xs outline-none hover:bg-orange-600 focus-visible:ring-2 focus-visible:ring-orange-300 disabled:cursor-default disabled:opacity-50" @click="recompute"><RefreshCw :size="14" :class="running ? 'animate-spin' : ''" aria-hidden="true" />{{ offline ? '离线快照' : running ? '正在检查…' : '运行固定检查' }}</button>
      </div></div>

      <div v-if="error" role="alert" class="mb-6 flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs leading-6 text-rose-700"><TriangleAlert :size="18" class="mt-0.5 shrink-0" aria-hidden="true" /><div><p class="font-medium">{{ state ? '检查失败，保留上次成功结果' : '数据加载失败' }}</p><p>{{ error }}</p><button v-if="!state" class="mt-2 cursor-pointer underline" @click="load">重新加载</button></div></div>
      <div v-if="loading" class="flex items-center justify-center gap-3 rounded-xl border border-slate-200 bg-white py-20 text-sm text-slate-400"><LoaderCircle :size="20" class="animate-spin" aria-hidden="true" />正在读取项目数据…</div>

      <div v-else-if="state" class="space-y-6">
        <OverviewView v-if="page === 'overview'" :state="state" @navigate="openCategory" />
        <template v-else-if="page === 'issues'">
          <DataTable :key="issueGroup" :title="issueTitle" :rows="state.report[issueGroup]" :columns="issueColumns" note="异常对象按原始编号定位。草稿也参与结构检查，只有相关工单受阻。点击列标题可以排序。"><template #controls><select v-model="issueGroup" aria-label="异常类别" class="rounded-lg border border-slate-200 px-3 py-2 text-xs outline-none focus:ring-2 focus:ring-orange-200"><option value="structure_errors">结构错误</option><option value="version_conflicts">版本冲突</option></select></template></DataTable>
          <DataTable title="受阻工单" :rows="state.report.order_status.filter(order => order.status === 'BLOCKED')" :columns="orderColumns" />
        </template>
        <template v-else-if="page === 'shortages'">
          <PlanningNotice :report="state.report" />
          <DataTable :key="mrpView" :title="mrpView === 'net_shortages' ? '按工单的已知净缺料' : '逐路径需求展开'" :rows="state.report[mrpView]" :columns="mrpView === 'net_shortages' ? shortageColumns : detailColumns" note="毛需求 − 本单预留 − 共享现货 − 按期在途 = 净额。自制净额继续展开，采购净额形成缺料。¹晚到量为运行结束后的剩余量，跨工单不可相加。"><template #controls><select v-model="mrpView" aria-label="缺料视图" class="rounded-lg border border-slate-200 px-3 py-2 text-xs outline-none focus:ring-2 focus:ring-orange-200"><option value="net_shortages">采购缺料建议</option><option value="mrp_details">全部展开与净额明细</option></select></template></DataTable>
        </template>
        <template v-else-if="page === 'approvals'">
          <div class="rounded-xl border border-blue-100 bg-blue-50/70 px-5 py-4 text-xs leading-6 text-blue-800"><p class="font-semibold">审批清单供责任人处理</p><p class="mt-1 text-blue-700/80">本示例不代替实际审批。台账审批完成后，需同步业务对象的发布或准入状态，再运行检查。</p></div>
          <DataTable title="待审批与待补提记录" :rows="state.report.pending_approvals" :columns="approvalColumns" />
        </template>
        <template v-else-if="page === 'data'">
          <DataTable :key="dataset" title="输入数据" :rows="dataRows" :columns="tableColumns[dataset]" note="修改项目 data/ 目录中的 JSON 后点击「运行固定检查」。页面只读展示输入，不写回主数据。"><template #controls><select v-model="dataset" aria-label="输入数据表" class="rounded-lg border border-slate-200 px-3 py-2 text-xs outline-none focus:ring-2 focus:ring-orange-200"><option v-for="option in dataOptions" :key="option.value" :value="option.value">{{ option.label }}</option></select></template></DataTable>
          <BomTree v-if="dataset === 'boms'" :data="state.data" :as-of="state.report.metadata.as_of_date" :invalid="state.report.metadata.planning_status === 'INPUT_INVALID'" />
        </template>
        <DataTable v-else-if="page === 'supply'" :key="supplyView" title="供应与库存分配" :rows="supplyRows" :columns="tableColumns[supplyView]" note="库存桥接展示初始可用量；实际分配按工单追溯。已收采购数量视为已进入现存库存，不再算作在途。"><template #controls><select v-model="supplyView" aria-label="供应数据表" class="rounded-lg border border-slate-200 px-3 py-2 text-xs outline-none focus:ring-2 focus:ring-orange-200"><option v-for="option in supplyOptions" :key="option.value" :value="option.value">{{ option.label }}</option></select></template></DataTable>
        <template v-else-if="page === 'rules'">
          <DataTable title="固定规则目录" :rows="state.rules" :columns="ruleColumns" note="规则不可通过页面关闭。修改规则行为需要修改 Python 引擎、测试及版本号；rules.json 是可审阅说明。" />
          <section class="rounded-xl border border-slate-200 bg-white shadow-xs"><h2 class="border-b border-slate-100 px-5 py-4 text-sm font-semibold">适用边界与模型假设</h2><ul class="divide-y divide-slate-100 px-5"><li v-for="assumption in state.report.metadata.assumptions" :key="assumption" class="py-3 text-xs leading-6 text-slate-500">{{ assumption }}</li></ul></section>
        </template>
      </div>
      <footer class="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-slate-200/80 pt-4 text-[10px] text-slate-400 print:hidden"><span>A-NET · EDFA 制造示例 / 全部数据为模拟</span><span class="flex flex-wrap items-center gap-3"><span class="inline-flex items-center gap-1.5"><CodeXml :size="12" aria-hidden="true" />Vue · TypeScript · Tailwind CSS</span><template v-if="state"><span class="text-slate-300">|</span><StatusBadge :value="state.report.metadata.planning_status" /></template></span></footer>
    </main>
  </div>
</template>
