<script setup lang="ts">
import { useAtendimentoStore } from '@/stores/atendimento'
import { corAvatar, hora, iniciais, rotuloIdioma } from '@/utils/formato'
import StatusEntrega from './StatusEntrega.vue'

const store = useAtendimentoStore()
</script>

<template>
  <aside class="lista">
    <header class="topo">
      <div class="avatar" :style="{ background: '#00a884' }">AR</div>
      <div class="agente">
        <strong>Ana Ribeiro</strong>
        <span class="disponivel"><i></i> Disponível</span>
      </div>
      <span class="marca">Ares Agent Desktop</span>
    </header>

    <div class="busca">
      <svg viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M15.5 14h-.8l-.3-.3A6.5 6.5 0 1 0 9.5 16a6.5 6.5 0 0 0 4.2-1.6l.3.3v.8l5 5 1.5-1.5-5-5Zm-6 0a4.5 4.5 0 1 1 0-9 4.5 4.5 0 0 1 0 9Z"/></svg>
      <input v-model="store.busca" placeholder="Pesquisar paciente ou código" />
    </div>

    <ul>
      <li
        v-for="c in store.ordenadas"
        :key="c.contactId"
        :class="{ ativo: c.contactId === store.selecionadaId, encerrada: c.estado === 'encerrada', emergencia: c.emergencia && c.estado !== 'encerrada' }"
        @click="store.selecionar(c.contactId)"
      >
        <div class="avatar" :style="{ background: corAvatar(c.paciente.nome) }">{{ iniciais(c.paciente.nome) }}</div>
        <div class="corpo">
          <div class="linha">
            <span class="nome">{{ c.paciente.nome }}</span>
            <span class="hora" :class="{ destaque: c.naoLidas > 0 }">{{ hora(store.ultimaMensagem(c)?.horario ?? '') }}</span>
          </div>
          <div class="linha">
            <span class="previa">
              <em v-if="c.pacienteDigitando" class="digitando">digitando…</em>
              <template v-else>
                <StatusEntrega v-if="store.ultimaMensagem(c)?.autor === 'atendente'" :status="store.ultimaMensagem(c)?.status" />
                {{ store.ultimaMensagem(c)?.texto }}
              </template>
            </span>
            <span v-if="c.naoLidas > 0" class="contador">{{ c.naoLidas }}</span>
          </div>
          <div class="selos">
            <span v-if="c.emergencia" class="selo vermelho">Emergência</span>
            <span v-if="c.estado === 'aguardando'" class="selo azul">Na fila</span>
            <span v-if="c.casoAberto" class="selo roxo">Caso aberto</span>
            <span class="selo cinza">{{ rotuloIdioma[c.idioma] }}</span>
            <span v-if="c.estado === 'encerrada'" class="selo cinza">Encerrada</span>
          </div>
        </div>
      </li>
    </ul>
  </aside>
</template>

<style scoped>
.lista { display: flex; flex-direction: column; background: var(--wa-painel); border-right: 1px solid var(--wa-borda); min-width: 0; }
.topo { display: flex; align-items: center; gap: 12px; padding: 10px 16px; background: var(--wa-cabecalho); height: 60px; }
.agente { display: flex; flex-direction: column; line-height: 1.25; font-size: 15px; }
.disponivel { font-size: 12.5px; color: var(--wa-texto-sec); display: flex; align-items: center; gap: 5px; }
.disponivel i { width: 8px; height: 8px; border-radius: 50%; background: #25d366; display: inline-block; }
.marca { margin-left: auto; font-size: 12px; color: var(--wa-texto-sec); font-weight: 600; }
.busca { display: flex; align-items: center; gap: 10px; margin: 8px 12px; padding: 0 14px; height: 38px; border-radius: 10px; background: var(--wa-cabecalho); color: var(--wa-icone); }
.busca input { border: 0; background: transparent; outline: none; flex: 1; font-size: 14px; color: var(--wa-texto); }
ul { list-style: none; margin: 0; padding: 0; overflow-y: auto; flex: 1; }
li { display: flex; gap: 12px; padding: 10px 14px 10px 14px; cursor: pointer; border-left: 4px solid transparent; }
li:hover { background: var(--wa-hover); }
li.ativo { background: var(--wa-selecionado); }
li.emergencia { border-left-color: var(--ares-emergencia); }
li.encerrada { opacity: 0.6; }
.avatar { width: 48px; height: 48px; border-radius: 50%; display: grid; place-items: center; color: #fff; font-weight: 600; font-size: 16px; flex: none; }
.topo .avatar { width: 40px; height: 40px; font-size: 14px; }
.corpo { flex: 1; min-width: 0; border-bottom: 1px solid var(--wa-borda); padding-bottom: 10px; }
.linha { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.nome { font-size: 16px; color: var(--wa-texto); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hora { font-size: 12px; color: var(--wa-texto-sec); flex: none; }
.hora.destaque { color: var(--wa-verde); font-weight: 600; }
.previa { font-size: 14px; color: var(--wa-texto-sec); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 2px; }
.digitando { color: var(--wa-verde); font-style: normal; }
.contador { background: var(--wa-verde); color: #fff; font-size: 12px; font-weight: 600; min-width: 20px; height: 20px; border-radius: 10px; display: grid; place-items: center; padding: 0 6px; }
.selos { display: flex; gap: 5px; margin-top: 6px; flex-wrap: wrap; }
.selo { font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 10px; }
.vermelho { background: #fde2e4; color: var(--ares-emergencia); }
.azul { background: #dcefff; color: #1565c0; }
.roxo { background: #ece6ff; color: #5b3fd1; }
.cinza { background: #eef0f2; color: #54656f; }
</style>
