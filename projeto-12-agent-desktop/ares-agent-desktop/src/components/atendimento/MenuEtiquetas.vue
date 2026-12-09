<script setup lang="ts">
import { computed, ref } from 'vue'
import { useAtendimentoStore } from '@/stores/atendimento'

const props = defineProps<{ contactId: string }>()
const store = useAtendimentoStore()
const aberto = ref(false)
const novoNome = ref('')
const CORES = ['#00a884', '#53bdeb', '#ffbc38', '#7f66ff', '#f15c6d', '#8696a0', '#e5534b', '#25d366']
const novaCor = ref(CORES[0]!)
const aplicadas = computed(() => new Set(store.etiquetasDe(props.contactId).map((e) => e.id)))

function criar() {
  const e = store.criarEtiqueta(novoNome.value, novaCor.value)
  if (e && !aplicadas.value.has(e.id)) store.alternarEtiqueta(props.contactId, e.id)
  novoNome.value = ''
}
</script>

<template>
  <div class="menu">
    <button class="gatilho" :class="{ ativo: aberto }" title="Etiquetas" @click="aberto = !aberto">
      <svg viewBox="0 0 24 24" width="20" height="20"><path fill="currentColor" d="M21.4 11.6 12.4 2.6A2 2 0 0 0 11 2H4a2 2 0 0 0-2 2v7c0 .6.2 1.1.6 1.4l9 9a2 2 0 0 0 2.8 0l7-7a2 2 0 0 0 0-2.8ZM6.5 8a1.5 1.5 0 1 1 0-3 1.5 1.5 0 0 1 0 3Z" /></svg>
    </button>
    <div v-if="aberto" class="fundo" @click="aberto = false"></div>
    <div v-if="aberto" class="painel">
      <h4>Etiquetas da conversa</h4>
      <label v-for="e in store.etiquetas" :key="e.id" class="item">
        <input type="checkbox" :checked="aplicadas.has(e.id)" @change="store.alternarEtiqueta(contactId, e.id)" />
        <i :style="{ background: e.cor }"></i>
        <span>{{ e.nome }}</span>
        <button class="apagar" title="Apagar etiqueta" @click.prevent="store.apagarEtiqueta(e.id)">×</button>
      </label>
      <div class="nova">
        <input v-model="novoNome" maxlength="30" placeholder="Nova etiqueta" @keydown.enter.prevent="criar" />
        <div class="cores">
          <button
            v-for="cor in CORES"
            :key="cor"
            :class="{ sel: cor === novaCor }"
            :style="{ background: cor }"
            :title="cor"
            @click="novaCor = cor"
          ></button>
        </div>
        <button class="criar" :disabled="!novoNome.trim()" @click="criar">Criar e aplicar</button>
      </div>
      <p class="nota">Salvas neste navegador. A integração com o contato do Connect entra no P13.</p>
    </div>
  </div>
</template>

<style scoped>
.menu { position: relative; }
.gatilho { border: 1px solid var(--wa-borda); background: #fff; color: #54656f; border-radius: 18px; width: 36px; height: 32px; display: grid; place-items: center; cursor: pointer; }
.gatilho.ativo, .gatilho:hover { color: var(--wa-verde); }
.fundo { position: fixed; inset: 0; z-index: 9; }
.painel { position: absolute; right: 0; top: 40px; width: 300px; background: #fff; border-radius: 10px; box-shadow: 0 6px 24px rgba(11,20,26,.2); padding: 14px; z-index: 10; }
h4 { margin: 0 0 8px; font-size: 14px; color: var(--wa-texto); }
.item { display: flex; align-items: center; gap: 10px; padding: 6px 2px; font-size: 14px; cursor: pointer; }
.item i { width: 14px; height: 14px; border-radius: 4px; flex: none; }
.item span { flex: 1; }
.apagar { border: 0; background: transparent; color: var(--wa-icone); font-size: 18px; cursor: pointer; visibility: hidden; }
.item:hover .apagar { visibility: visible; }
.apagar:hover { color: var(--ares-emergencia); }
.nova { border-top: 1px solid var(--wa-borda); margin-top: 8px; padding-top: 10px; display: flex; flex-direction: column; gap: 8px; }
.nova input { border: 1px solid var(--wa-borda); border-radius: 8px; padding: 8px 10px; font-size: 14px; outline: none; }
.nova input:focus { border-color: var(--wa-verde); }
.cores { display: flex; gap: 6px; }
.cores button { width: 20px; height: 20px; border-radius: 50%; border: 2px solid transparent; cursor: pointer; }
.cores button.sel { border-color: var(--wa-texto); }
.criar { border: 0; background: var(--wa-verde); color: #fff; border-radius: 16px; padding: 7px; font-weight: 600; cursor: pointer; }
.criar:disabled { opacity: .5; cursor: default; }
.nota { margin: 10px 0 0; font-size: 11.5px; color: var(--wa-texto-sec); }
</style>
