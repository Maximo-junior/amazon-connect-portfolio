<script setup lang="ts">
import { computed } from 'vue'
import { useAtendimentoStore } from '@/stores/atendimento'
import { corAvatar, iniciais, rotuloMotivo } from '@/utils/formato'

const store = useAtendimentoStore()
const c = computed(() => store.selecionada)
const nomeIdioma: Record<string, string> = { pt_BR: 'Português (pt_BR)', en_US: 'Inglês (en_US)' }
</script>

<template>
  <aside v-if="c" class="painel">
    <header class="topo">Dados do paciente</header>
    <div class="perfil">
      <div class="avatar" :style="{ background: corAvatar(c.paciente.nome) }">{{ iniciais(c.paciente.nome) }}</div>
      <h3>{{ c.paciente.nome }}</h3>
      <span>Código Ares {{ c.paciente.pacienteId }}</span>
    </div>

    <div v-if="c.emergencia" class="alerta">
      <strong>Emergência sinalizada</strong>
      <span>A orientação fixa foi enviada antes da transferência.</span>
    </div>

    <dl class="ficha">
      <div><dt>Motivo do contato</dt><dd>{{ rotuloMotivo[c.motivoContato] ?? c.motivoContato }}</dd></div>
      <div><dt>Idioma</dt><dd>{{ nomeIdioma[c.idioma] }}</dd></div>
      <div><dt>Canal</dt><dd>Chat</dd></div>
      <div>
        <dt>Caso</dt>
        <dd v-if="c.casoAberto"><span class="caso">{{ c.casoAberto }}</span> aberto</dd>
        <dd v-else>Nenhum caso aberto</dd>
      </div>
    </dl>

    <div class="resumo">
      <span class="rotulo">Resumo da recepção com IA</span>
      <p>{{ c.resumoIA }}</p>
    </div>
  </aside>
</template>

<style scoped>
.painel { background: var(--wa-painel); border-left: 1px solid var(--wa-borda); overflow-y: auto; min-width: 0; }
.topo { height: 60px; display: flex; align-items: center; padding: 0 20px; background: var(--wa-cabecalho); font-size: 16px; color: var(--wa-texto); }
.perfil { display: flex; flex-direction: column; align-items: center; padding: 24px 20px 18px; border-bottom: 8px solid var(--wa-cabecalho); }
.avatar { width: 96px; height: 96px; border-radius: 50%; display: grid; place-items: center; color: #fff; font-size: 34px; font-weight: 600; }
.perfil h3 { margin: 14px 0 2px; font-size: 20px; font-weight: 500; color: var(--wa-texto); }
.perfil span { color: var(--wa-texto-sec); font-size: 14px; }
.alerta { margin: 14px 16px 0; padding: 12px 14px; border-radius: 10px; background: #fde2e4; color: #8f1d2c; display: flex; flex-direction: column; gap: 3px; font-size: 13px; }
.alerta strong { font-size: 14px; color: var(--ares-emergencia); }
.ficha { margin: 0; padding: 8px 20px; }
.ficha div { padding: 10px 0; border-bottom: 1px solid var(--wa-borda); }
dt { font-size: 12.5px; color: var(--wa-texto-sec); margin-bottom: 3px; }
dd { margin: 0; font-size: 15px; color: var(--wa-texto); }
.caso { background: #ece6ff; color: #5b3fd1; font-weight: 600; padding: 2px 8px; border-radius: 8px; font-size: 13px; }
.resumo { margin: 14px 16px 20px; padding: 14px; border-radius: 10px; background: #e7f3ff; }
.rotulo { font-size: 12px; font-weight: 700; color: #1565c0; text-transform: uppercase; letter-spacing: .03em; }
.resumo p { margin: 6px 0 0; font-size: 14.5px; line-height: 1.45; color: var(--wa-texto); }
</style>
