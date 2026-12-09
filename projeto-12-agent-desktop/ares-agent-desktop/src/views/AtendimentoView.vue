<script setup lang="ts">
import ListaConversas from '@/components/atendimento/ListaConversas.vue'
import JanelaConversa from '@/components/atendimento/JanelaConversa.vue'
import PainelPaciente from '@/components/atendimento/PainelPaciente.vue'
</script>

<template>
  <main class="desktop">
    <ListaConversas />
    <JanelaConversa />
    <PainelPaciente />
  </main>
</template>

<style scoped>
.desktop { display: grid; grid-template-columns: minmax(320px, 30%) 1fr 340px; height: 100vh; overflow: hidden; }
@media (max-width: 1200px) { .desktop { grid-template-columns: 340px 1fr; } .desktop > :last-child { display: none; } }
</style>
