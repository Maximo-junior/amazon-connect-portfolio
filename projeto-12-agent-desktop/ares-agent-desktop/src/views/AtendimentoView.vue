<script setup lang="ts">
import { onMounted, ref } from 'vue'
import ListaConversas from '@/components/atendimento/ListaConversas.vue'
import JanelaConversa from '@/components/atendimento/JanelaConversa.vue'
import PainelPaciente from '@/components/atendimento/PainelPaciente.vue'
import { useAtendimentoStore } from '@/stores/atendimento'

const store = useAtendimentoStore()
const ccp = ref<HTMLElement | null>(null)

onMounted(async () => {
  if (store.modo !== 'connect' || !ccp.value) return
  // import dinamico: o modo mock nao carrega as bibliotecas do Connect
  const { iniciarConnect } = await import('@/services/connect')
  iniciarConnect(ccp.value, store)
})
</script>

<template>
  <main class="desktop">
    <ListaConversas />
    <JanelaConversa />
    <PainelPaciente />
  </main>
  <div v-if="store.erroConexao" class="erro">
    {{ store.erroConexao }}
    <button title="Fechar" @click="store.erroConexao = null">×</button>
  </div>
  <!-- CCP oficial fica oculto: a tela usa so os dados e eventos dele -->
  <div ref="ccp" class="ccp-oculto" aria-hidden="true"></div>
</template>

<style scoped>
.desktop { display: grid; grid-template-columns: minmax(320px, 30%) 1fr 340px; height: 100vh; overflow: hidden; }
@media (max-width: 1200px) { .desktop { grid-template-columns: 340px 1fr; } .desktop > :last-child { display: none; } }
.erro button { border: 0; background: transparent; color: inherit; font-size: 18px; margin-left: 10px; cursor: pointer; }
.erro { position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%); background: #fde2e4; color: #8f1d2c; padding: 10px 18px; border-radius: 10px; font-size: 14px; box-shadow: 0 4px 16px rgba(0,0,0,.15); }
.ccp-oculto { position: fixed; width: 1px; height: 1px; left: -9999px; top: 0; overflow: hidden; }
</style>
