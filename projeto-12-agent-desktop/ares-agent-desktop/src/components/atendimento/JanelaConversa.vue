<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useAtendimentoStore } from '@/stores/atendimento'
import { opcoesTabulacao, respostasRapidasMock } from '@/mocks/conversas'
import { corAvatar, hora, iniciais, primeiroNome, rotuloIdioma } from '@/utils/formato'
import StatusEntrega from './StatusEntrega.vue'

const store = useAtendimentoStore()
const c = computed(() => store.selecionada)

const texto = ref('')
const areaMensagens = ref<HTMLElement | null>(null)
const campo = ref<HTMLInputElement | null>(null)
const mostrarTabulacao = ref(false)
const tabulacaoEscolhida = ref('')

// Respostas rapidas: abrem quando a atendente digita "/" no inicio
const filtroRapidas = computed(() => (texto.value.startsWith('/') ? texto.value.slice(1).toLowerCase() : null))
const rapidasFiltradas = computed(() =>
  filtroRapidas.value === null
    ? []
    : respostasRapidasMock.filter((r) => r.atalho.includes(filtroRapidas.value ?? '') || r.titulo.toLowerCase().includes(filtroRapidas.value ?? '')),
)

function usarRapida(modelo: string) {
  texto.value = modelo.replace(/\{\{primeiroNome\}\}/g, primeiroNome(c.value?.paciente.nome ?? ''))
  nextTick(() => campo.value?.focus())
}

function enviar() {
  if (rapidasFiltradas.value.length && filtroRapidas.value !== null) {
    usarRapida(rapidasFiltradas.value[0]!.texto)
    return
  }
  store.enviar(texto.value)
  texto.value = ''
}

function confirmarEncerramento() {
  if (!c.value || !tabulacaoEscolhida.value) return
  store.encerrar(c.value.contactId, tabulacaoEscolhida.value)
  mostrarTabulacao.value = false
  tabulacaoEscolhida.value = ''
}

async function rolarParaFim() {
  await nextTick()
  if (areaMensagens.value) areaMensagens.value.scrollTop = areaMensagens.value.scrollHeight
}
watch(() => [store.selecionadaId, c.value?.mensagens.length], rolarParaFim, { immediate: true })
</script>

<template>
  <section v-if="c" class="janela">
    <header class="topo">
      <div class="avatar" :style="{ background: corAvatar(c.paciente.nome) }">{{ iniciais(c.paciente.nome) }}</div>
      <div class="titulo">
        <strong>{{ c.paciente.nome }}</strong>
        <span v-if="c.pacienteDigitando" class="digitando">digitando…</span>
        <span v-else>código {{ c.paciente.pacienteId }} · chat</span>
      </div>
      <div class="selos">
        <span v-if="c.emergencia" class="selo vermelho">Emergência</span>
        <span v-if="c.casoAberto" class="selo roxo">Caso {{ c.casoAberto }}</span>
        <span class="selo cinza">{{ rotuloIdioma[c.idioma] }}</span>
      </div>
      <button v-if="c.estado === 'ativa'" class="btn-encerrar" @click="mostrarTabulacao = true">Encerrar</button>
    </header>

    <div ref="areaMensagens" class="mensagens">
      <div class="dia"><span>Hoje</span></div>
      <template v-for="m in c.mensagens" :key="m.id">
        <div v-if="m.autor === 'sistema'" class="sistema"><span>{{ m.texto }}</span></div>
        <div v-else class="linha" :class="m.autor === 'paciente' ? 'entrada' : 'saida'">
          <div class="balao" :class="m.autor">
            <span v-if="m.autor === 'bot'" class="autor-bot">Recepcionista de IA</span>
            <span class="txt">{{ m.texto }}</span>
            <span class="meta">
              {{ hora(m.horario) }}
              <StatusEntrega v-if="m.autor === 'atendente'" :status="m.status" />
            </span>
          </div>
        </div>
      </template>
      <div v-if="c.pacienteDigitando" class="linha entrada">
        <div class="balao paciente pontos"><i></i><i></i><i></i></div>
      </div>
    </div>

    <footer v-if="c.estado === 'aguardando'" class="faixa">
      <span>{{ primeiroNome(c.paciente.nome) }} está na fila aguardando atendimento.</span>
      <button class="btn-aceitar" @click="store.aceitar(c.contactId)">Aceitar conversa</button>
    </footer>
    <footer v-else-if="c.estado === 'encerrada'" class="faixa">
      <span>Conversa encerrada · {{ c.tabulacao }}</span>
    </footer>
    <footer v-else class="compositor">
      <ul v-if="rapidasFiltradas.length" class="rapidas">
        <li v-for="r in rapidasFiltradas" :key="r.atalho" @click="usarRapida(r.texto)">
          <strong>/{{ r.atalho }}</strong> <span>{{ r.titulo }}</span>
        </li>
      </ul>
      <input
        ref="campo"
        v-model="texto"
        placeholder="Digite uma mensagem ou / para respostas rápidas"
        @keydown.enter.prevent="enviar"
      />
      <button class="btn-enviar" :disabled="!texto.trim()" title="Enviar" @click="enviar">
        <svg viewBox="0 0 24 24" width="22" height="22"><path fill="currentColor" d="M2 21 23 12 2 3v7l15 2-15 2z"/></svg>
      </button>
    </footer>

    <div v-if="mostrarTabulacao" class="modal-fundo" @click.self="mostrarTabulacao = false">
      <div class="modal">
        <h3>Encerrar conversa</h3>
        <p>Qual foi o resultado do atendimento de {{ primeiroNome(c.paciente.nome) }}?</p>
        <label v-for="op in opcoesTabulacao" :key="op" class="opcao">
          <input v-model="tabulacaoEscolhida" type="radio" name="tab" :value="op" /> {{ op }}
        </label>
        <div class="acoes">
          <button class="btn-sec" @click="mostrarTabulacao = false">Cancelar</button>
          <button class="btn-aceitar" :disabled="!tabulacaoEscolhida" @click="confirmarEncerramento">Encerrar</button>
        </div>
      </div>
    </div>
  </section>

  <section v-else class="vazio">
    <h2>Ares Agent Desktop</h2>
    <p>Selecione uma conversa para começar.</p>
  </section>
</template>

<style scoped>
.janela { display: flex; flex-direction: column; min-width: 0; position: relative; background: var(--wa-fundo-chat); }
.topo { display: flex; align-items: center; gap: 12px; padding: 10px 16px; background: var(--wa-cabecalho); height: 60px; border-left: 1px solid var(--wa-borda); }
.avatar { width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; color: #fff; font-weight: 600; flex: none; }
.titulo { display: flex; flex-direction: column; line-height: 1.25; font-size: 13px; color: var(--wa-texto-sec); }
.titulo strong { font-size: 16px; color: var(--wa-texto); font-weight: 500; }
.digitando { color: var(--wa-verde); }
.selos { display: flex; gap: 6px; margin-left: auto; }
.selo { font-size: 11.5px; font-weight: 600; padding: 3px 10px; border-radius: 10px; }
.vermelho { background: #fde2e4; color: var(--ares-emergencia); }
.roxo { background: #ece6ff; color: #5b3fd1; }
.cinza { background: #fff; color: #54656f; }
.btn-encerrar { border: 1px solid var(--wa-borda); background: #fff; color: var(--wa-texto); border-radius: 18px; padding: 6px 14px; cursor: pointer; font-size: 13px; }
.btn-encerrar:hover { background: #fde2e4; color: var(--ares-emergencia); }
.mensagens { flex: 1; overflow-y: auto; padding: 16px 7%; display: flex; flex-direction: column; gap: 3px;
  background-color: var(--wa-fundo-chat);
  background-image: radial-gradient(rgba(0,0,0,.035) 1px, transparent 1px);
  background-size: 18px 18px; }
.dia, .sistema { display: flex; justify-content: center; margin: 8px 0; }
.dia span, .sistema span { background: #fff; color: var(--wa-texto-sec); font-size: 12.5px; padding: 5px 12px; border-radius: 8px; box-shadow: 0 1px .5px rgba(11,20,26,.13); }
.sistema span { background: #fff8c5; color: #54656f; }
.linha { display: flex; }
.linha.saida { justify-content: flex-end; }
.balao { max-width: 65%; padding: 6px 9px 8px; border-radius: 8px; box-shadow: 0 1px .5px rgba(11,20,26,.13); font-size: 14.2px; line-height: 19px; color: var(--wa-texto); position: relative; }
.balao.paciente { background: #fff; border-top-left-radius: 0; }
.balao.atendente { background: var(--wa-saida); border-top-right-radius: 0; }
.balao.bot { background: #e7f3ff; border-top-right-radius: 0; }
.autor-bot { display: block; font-size: 12.5px; font-weight: 600; color: #1565c0; margin-bottom: 2px; }
.txt { white-space: pre-wrap; word-wrap: break-word; }
.meta { float: right; margin: 6px 0 -4px 10px; font-size: 11px; color: var(--wa-texto-sec); display: inline-flex; gap: 3px; align-items: center; }
.pontos { display: flex; gap: 4px; padding: 12px 14px; }
.pontos i { width: 7px; height: 7px; border-radius: 50%; background: #8696a0; animation: pulo 1.2s infinite; }
.pontos i:nth-child(2) { animation-delay: .2s; }
.pontos i:nth-child(3) { animation-delay: .4s; }
@keyframes pulo { 0%, 60%, 100% { opacity: .35; transform: translateY(0) } 30% { opacity: 1; transform: translateY(-3px) } }
.compositor, .faixa { display: flex; align-items: center; gap: 10px; padding: 10px 16px; background: var(--wa-cabecalho); position: relative; }
.faixa { justify-content: center; color: var(--wa-texto-sec); font-size: 14px; gap: 16px; }
.compositor input { flex: 1; border: 0; outline: none; border-radius: 8px; padding: 11px 14px; font-size: 15px; background: #fff; color: var(--wa-texto); }
.btn-enviar { border: 0; background: transparent; color: var(--wa-icone); cursor: pointer; display: grid; place-items: center; }
.btn-enviar:not(:disabled) { color: var(--wa-verde); }
.btn-aceitar { border: 0; background: var(--wa-verde); color: #fff; border-radius: 18px; padding: 8px 18px; font-weight: 600; cursor: pointer; }
.btn-aceitar:disabled { opacity: .5; cursor: default; }
.btn-sec { border: 1px solid var(--wa-borda); background: #fff; border-radius: 18px; padding: 8px 18px; cursor: pointer; }
.rapidas { position: absolute; bottom: 62px; left: 16px; right: 16px; list-style: none; margin: 0; padding: 6px 0; background: #fff; border-radius: 10px; box-shadow: 0 4px 16px rgba(11,20,26,.18); }
.rapidas li { padding: 9px 16px; cursor: pointer; font-size: 14px; display: flex; gap: 10px; }
.rapidas li:hover { background: var(--wa-hover); }
.rapidas strong { color: var(--wa-verde); }
.modal-fundo { position: absolute; inset: 0; background: rgba(11,20,26,.35); display: grid; place-items: center; z-index: 5; }
.modal { background: #fff; border-radius: 12px; padding: 22px 26px; width: 380px; box-shadow: 0 10px 30px rgba(0,0,0,.2); }
.modal h3 { margin: 0 0 6px; font-size: 18px; color: var(--wa-texto); }
.modal p { margin: 0 0 14px; color: var(--wa-texto-sec); font-size: 14px; }
.opcao { display: flex; gap: 10px; align-items: center; padding: 7px 0; font-size: 14.5px; cursor: pointer; }
.acoes { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }
.vazio { display: grid; place-content: center; text-align: center; background: var(--wa-cabecalho); color: var(--wa-texto-sec); border-bottom: 6px solid var(--wa-verde); }
.vazio h2 { color: var(--wa-texto); font-weight: 300; font-size: 30px; margin: 0 0 8px; }
</style>
