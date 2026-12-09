<script setup lang="ts">
import type { StatusEntrega } from '@/types/atendimento'
defineProps<{ status?: StatusEntrega }>()
</script>

<template>
  <span class="tique" :class="status" :title="status">
    <svg v-if="status === 'enviando'" viewBox="0 0 16 15" width="15" height="14">
      <circle cx="8" cy="8" r="5.5" fill="none" stroke="currentColor" stroke-width="1.3" />
      <path d="M8 5v3.2l2 1.3" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" />
    </svg>
    <svg v-else-if="status === 'enviada'" viewBox="0 0 16 15" width="16" height="15">
      <path d="M3 8.2l3 3 7-7.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
    </svg>
    <svg v-else-if="status" viewBox="0 0 18 15" width="18" height="15">
      <path d="M1.5 8.2l3 3 7-7.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
      <path d="M7.5 11.2l7-7.4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
    </svg>
  </span>
</template>

<style scoped>
.tique { display: inline-flex; color: var(--wa-icone); vertical-align: -3px; }
.tique.lida { color: var(--wa-lida); }
</style>
