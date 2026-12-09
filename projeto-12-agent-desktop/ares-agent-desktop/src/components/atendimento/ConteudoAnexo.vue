<script setup lang="ts">
import { onMounted } from 'vue'
import type { Mensagem } from '@/types/atendimento'
import { useAtendimentoStore } from '@/stores/atendimento'
import { tamanhoLegivel } from '@/utils/anexos'
import PlayerAudio from './PlayerAudio.vue'

const props = defineProps<{ contactId: string; mensagem: Mensagem }>()
const store = useAtendimentoStore()
onMounted(() => store.carregarUrlAnexo(props.contactId, props.mensagem.id))
</script>

<template>
  <div v-if="mensagem.anexo" class="anexo">
    <a v-if="mensagem.anexo.tipo === 'imagem'" class="imagem" :href="mensagem.anexo.url" target="_blank" rel="noopener">
      <img v-if="mensagem.anexo.url" :src="mensagem.anexo.url" :alt="mensagem.anexo.nome" />
      <span v-else class="carregando">Carregando imagem…</span>
    </a>
    <PlayerAudio
      v-else-if="mensagem.anexo.tipo === 'audio'"
      :url="mensagem.anexo.url"
      :duracao-inicial="mensagem.anexo.duracao"
      :saida="mensagem.autor === 'atendente'"
    />
    <a v-else class="documento" :href="mensagem.anexo.url" target="_blank" rel="noopener">
      <span class="icone" :class="{ pdf: /\.pdf$/i.test(mensagem.anexo.nome) }">
        {{ (mensagem.anexo.nome.split('.').pop() ?? 'doc').toUpperCase() }}
      </span>
      <span class="info">
        <strong>{{ mensagem.anexo.nome }}</strong>
        <small>{{ tamanhoLegivel(mensagem.anexo.tamanho) || 'Documento' }}</small>
      </span>
    </a>
  </div>
</template>

<style scoped>
.imagem { display: block; margin: -2px -5px 4px; }
.imagem img { display: block; max-width: 300px; max-height: 320px; border-radius: 6px; object-fit: cover; }
.carregando { display: grid; place-items: center; width: 240px; height: 160px; background: rgba(0,0,0,.05); border-radius: 6px; font-size: 13px; color: var(--wa-texto-sec); }
.documento { display: flex; align-items: center; gap: 10px; background: rgba(0,0,0,.04); border-radius: 6px; padding: 10px 12px; margin-bottom: 4px; text-decoration: none; color: inherit; min-width: 240px; }
.icone { width: 36px; height: 44px; border-radius: 4px; background: #5b7fde; color: #fff; font-size: 10px; font-weight: 700; display: grid; place-items: center; flex: none; }
.icone.pdf { background: #e5534b; }
.info { display: flex; flex-direction: column; min-width: 0; }
.info strong { font-size: 14px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 220px; }
.info small { font-size: 12px; color: var(--wa-texto-sec); }
</style>
