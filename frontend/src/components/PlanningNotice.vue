<script setup lang="ts">
import { TriangleAlert } from '@lucide/vue'
import type { BomReport } from '../types'
defineProps<{ report: BomReport }>()
</script>

<template>
  <div v-if="report.metadata.planning_status !== 'COMPLETE'" class="flex gap-3 rounded-xl border border-amber-200/70 bg-amber-50/80 p-4" role="status">
    <TriangleAlert :size="19" class="mt-0.5 shrink-0 text-amber-600" aria-hidden="true" />
    <div><p class="text-xs font-semibold text-amber-900">{{ report.metadata.planning_status === 'INPUT_INVALID' ? '输入校验失败 · 缺料计算已暂停' : `${report.summary.blocked_orders} 个工单受阻 · 当前为部分计划` }}</p><p class="mt-1 text-xs leading-6 text-amber-800/80">{{ report.metadata.planning_note }}。请先处理结构、版本或输入问题，再重新运行检查。</p></div>
  </div>
</template>
