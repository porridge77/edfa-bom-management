<script setup lang="ts">
import { computed, ref } from 'vue'
import { Network } from '@lucide/vue'
import type { ProjectData } from '../types'
import { buildBomTree } from '../lib/bomTree'
import BomTreeNode from './BomTreeNode.vue'

const props = defineProps<{ data: ProjectData; asOf: string; invalid?: boolean }>()
const selected = ref(props.data.boms[0]?.bom_id ?? '')
const tree = computed(() => {
  const bom = props.data.boms.find(item => item.bom_id === selected.value) ?? props.data.boms[0]
  return !props.invalid && bom ? buildBomTree(bom, props.data, props.asOf) : null
})
</script>

<template>
  <section class="min-w-0 overflow-hidden rounded-xl border border-slate-200/80 bg-white shadow-xs">
    <div class="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
      <h2 class="flex items-center gap-2 text-sm font-semibold"><Network :size="17" class="text-orange-500" aria-hidden="true" />BOM 结构浏览</h2>
      <span class="text-[11px] text-slate-400">树按快照日预览 · MRP 按工单需求日选版</span>
    </div>
    <div class="border-b border-slate-100 px-5 py-3">
      <select v-model="selected" aria-label="选择 BOM 结构" class="max-w-full rounded-lg border border-slate-200 px-3 py-2 text-xs outline-none focus:ring-2 focus:ring-orange-200">
        <option v-for="bom in data.boms" :key="bom.bom_id" :value="bom.bom_id">{{ bom.bom_id }} · {{ bom.material_id }}@{{ bom.revision }}</option>
      </select>
    </div>
    <p v-if="invalid" class="p-5 text-xs text-rose-600">输入模式错误，请先修复 S001 问题，再浏览产品结构。</p>
    <div v-else-if="tree" class="max-h-[520px] overflow-auto px-5 py-4"><ul><BomTreeNode :node="tree" root /></ul></div>
    <p v-else class="p-5 text-xs text-slate-400">暂无 BOM 结构</p>
  </section>
</template>
