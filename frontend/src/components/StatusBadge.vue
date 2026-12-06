<script setup lang="ts">
import { computed } from 'vue'
import { statusLabels, formatValue } from '../lib/format'

const props = defineProps<{ value: unknown; label?: string }>()
const text = computed(() => props.label ?? statusLabels[String(props.value)] ?? formatValue(props.value))
const tone = computed(() => {
  const value = String(props.value)
  if (['BLOCKED', 'ERROR', 'REJECTED', 'OBSOLETE', 'INPUT_INVALID'].includes(value)) return 'bg-rose-50 text-rose-700 ring-rose-200/60'
  if (['PENDING', 'DRAFT', 'PENDING_APPROVAL', 'MISSING', 'WARNING', 'QUALITY_HOLD', 'PARTIAL'].includes(value)) return 'bg-amber-50 text-amber-800 ring-amber-200/60'
  if (['PLANNED', 'ACTIVE', 'APPROVED', 'RELEASED', 'CONFIRMED', 'AVAILABLE', 'COMPLETE'].includes(value)) return 'bg-emerald-50 text-emerald-700 ring-emerald-200/60'
  return 'bg-slate-100 text-slate-600 ring-slate-200/60'
})
</script>

<template>
  <span class="inline-flex items-center rounded-md px-2 py-1 text-[11px] leading-4 font-medium whitespace-nowrap ring-1 ring-inset" :class="tone">{{ text }}</span>
</template>
