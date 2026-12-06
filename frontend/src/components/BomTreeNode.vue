<script setup lang="ts">
import { Box, CornerDownRight, TriangleAlert } from '@lucide/vue'
import type { TreeNode } from '../lib/bomTree'
defineProps<{ node: TreeNode; root?: boolean }>()
</script>

<template>
  <li class="py-1">
    <div class="flex items-center gap-2 whitespace-nowrap text-xs leading-7">
      <Box v-if="root" :size="15" class="shrink-0 text-orange-500" aria-hidden="true" />
      <CornerDownRight v-else :size="13" class="shrink-0 text-slate-300" aria-hidden="true" />
      <span :class="root ? 'rounded-md bg-slate-100 px-2 font-medium text-slate-700' : 'text-slate-600'">{{ node.label }}</span>
      <span v-if="node.warning" class="inline-flex items-center gap-1 rounded-md bg-rose-50 px-2 text-[11px] text-rose-600"><TriangleAlert :size="12" aria-hidden="true" />{{ node.warning }}</span>
    </div>
    <ul v-if="node.children.length" class="ml-2 border-l border-slate-200 pl-5">
      <BomTreeNode v-for="child in node.children" :key="child.key" :node="child" :root="!!child.children.length && !child.label.includes(' × ')" />
    </ul>
  </li>
</template>
