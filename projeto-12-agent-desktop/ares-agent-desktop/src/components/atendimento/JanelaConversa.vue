<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useAtendimentoStore } from '@/stores/atendimento'
import { opcoesTabulacao } from '@/mocks/conversas'
import type { Citacao, Mensagem, RespostaRapida } from '@/types/atendimento'
import { corAvatar, hora, iniciais, primeiroNome, rotuloIdioma } from '@/utils/formato'
import { EXTENSOES_ACEITAS, duracaoLegivel } from '@/utils/anexos'
import { Gravador } from '@/utils/gravador'
import StatusEntrega from './StatusEntrega.vue'
import ConteudoAnexo from './ConteudoAnexo.vue'
import MenuEtiquetas from './MenuEtiquetas.vue'

const store = useAtendimentoStore()
const c = computed(() => store.selecionada)

const texto = ref('')
const areaMensagens = ref<HTMLElement | null>(null)
const campo = ref<HTMLInputElement | null>(null)
const seletorArquivo = ref<HTMLInputElement | null>(null)
const mostrarTabulacao = ref(false)
const tabulacaoEscolhida = ref('')
const mostrarEmojis = ref(false)

const EMOJIS = [
  '😀', '😃', '😄', '😁', '😊', '🙂', '😉', '😍', '🥰', '😘', '😅', '😂', '🤗', '🤔', '😐', '😕',
  '😢', '😭', '😮', '😴', '🙏', '👍', '👎', '👏', '🙌', '👋', '🤝', '💪', '✌️', '👌', '☝️', '✅',
  '❌', '⚠️', '❤️', '💙', '💚', '⭐', '🎉', '🔥', '📅', '⏰', '📞', '💬', '📄', '📎', '🏥', '🩺',
  '💊', '🧪', '🩸', '🚑', '😷', '🤒',
]

// ---------- respostas rapidas ----------
const filtroRapidas = computed(() => (texto.value.startsWith('/') ? texto.value.slice(1).toLowerCase() : null))
const rapidasFiltradas = ref<RespostaRapida[]>([])
let buscaRapidas = 0
watch(filtroRapidas, async (f) => {
  if (f === null) {
    rapidasFiltradas.value = []
    return
  }
  const id = ++buscaRapidas
  const resultado = await store.buscarRespostasRapidas(f)
  if (id === buscaRapidas && filtroRapidas.value !== null) rapidasFiltradas.value = resultado.slice(0, 8)
})
function usarRapida(modelo: string) {
  const nome = primeiroNome(c.value?.paciente.nome ?? '')
  const agente = primeiroNome(store.agente.nome)
  // aceita o marcador ficticio do mock e os atributos usados nas quick responses do Connect
  texto.value = modelo
    .replace(/\{\{primeiroNome\}\}/g, nome)
    .replace(/\$\.(Attributes\.primeiroNome|Customer\.FirstName)/g, nome)
    .replace(/\$\.Agent\.FirstName/g, agente)
  rapidasFiltradas.value = []
  nextTick(() => campo.value?.focus())
}

// ---------- responder uma mensagem especifica ----------
const respondendo = ref<Citacao | null>(null)
function rotuloAutor(m: Mensagem): string {
  if (m.autor === 'paciente') return c.value?.paciente.nome ?? 'Paciente'
  if (m.autor === 'bot') return 'Recepcionista de IA'
  return 'Você'
}
function responder(m: Mensagem) {
  const resumo = m.anexo ? (m.anexo.tipo === 'imagem' ? '📷 Foto' : m.anexo.tipo === 'audio' ? '🎤 Áudio' : `📄 ${m.anexo.nome}`) : m.texto
  respondendo.value = { autor: rotuloAutor(m), texto: resumo }
  nextTick(() => campo.value?.focus())
}

function enviar() {
  if (rapidasFiltradas.value.length && filtroRapidas.value !== null) {
    usarRapida(rapidasFiltradas.value[0]!.texto)
    return
  }
  store.enviar(texto.value, respondendo.value ?? undefined)
  texto.value = ''
  respondendo.value = null
  mostrarEmojis.value = false
}

function inserirEmoji(e: string) {
  const el = campo.value
  const pos = el?.selectionStart ?? texto.value.length
  texto.value = texto.value.slice(0, pos) + e + texto.value.slice(pos)
  nextTick(() => {
    el?.focus()
    el?.setSelectionRange(pos + e.length, pos + e.length)
  })
}

// ---------- anexos ----------
function escolherArquivo(e: Event) {
  const input = e.target as HTMLInputElement
  for (const arquivo of Array.from(input.files ?? [])) store.enviarAnexo(arquivo)
  input.value = ''
}

// ---------- audio ----------
const gravador = new Gravador()
const gravando = ref(false)
const segundos = ref(0)
let relogio: ReturnType<typeof setInterval> | undefined
const LIMITE_SEGUNDOS = 120

async function comecarGravacao() {
  try {
    await gravador.iniciar()
  } catch {
    store.erroConexao = 'Sem acesso ao microfone. Libere o microfone para localhost no navegador.'
    return
  }
  gravando.value = true
  segundos.value = 0
  relogio = setInterval(() => {
    segundos.value = Math.floor((Date.now() - gravador.inicio) / 1000)
    if (segundos.value >= LIMITE_SEGUNDOS) void enviarGravacao()
  }, 250)
}
function cancelarGravacao() {
  clearInterval(relogio)
  gravador.cancelar()
  gravando.value = false
}
async function enviarGravacao() {
  clearInterval(relogio)
  gravando.value = false
  try {
    const { arquivo, duracao } = await gravador.parar()
    store.enviarAnexo(arquivo, duracao)
  } catch {
    store.erroConexao = 'Não foi possível processar o áudio gravado.'
  }
}
onBeforeUnmount(() => gravando.value && cancelarGravacao())

// ---------- encerramento ----------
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
        <span v-for="e in store.etiquetasDe(c.contactId)" :key="e.id" class="selo" :style="{ background: e.cor, color: '#fff' }">{{ e.nome }}</span>
        <span class="selo cinza">{{ rotuloIdioma[c.idioma] }}</span>
      </div>
      <MenuEtiquetas :contact-id="c.contactId" />
      <button v-if="c.estado === 'ativa' || c.estado === 'pos'" class="btn-encerrar" @click="mostrarTabulacao = true">Encerrar</button>
    </header>

    <div ref="areaMensagens" class="mensagens">
      <div class="dia"><span>Hoje</span></div>
      <template v-for="m in c.mensagens" :key="m.id">
        <div v-if="m.autor === 'sistema'" class="sistema"><span>{{ m.texto }}</span></div>
        <div v-else class="linha" :class="m.autor === 'paciente' ? 'entrada' : 'saida'">
          <div class="balao" :class="m.autor">
            <button v-if="c.estado === 'ativa'" class="btn-responder" title="Responder" @click="responder(m)">
              <svg viewBox="0 0 24 24" width="16" height="16"><path fill="currentColor" d="M10 9V5l-7 7 7 7v-4.1c5 0 8.5 1.6 11 5.1-1-5-4-10-11-11z" /></svg>
            </button>
            <span v-if="m.autor === 'bot'" class="autor-bot">Recepcionista de IA</span>
            <div v-if="m.citacao" class="citacao">
              <strong>{{ m.citacao.autor }}</strong>
              <span>{{ m.citacao.texto }}</span>
            </div>
            <ConteudoAnexo v-if="m.anexo" :contact-id="c.contactId" :mensagem="m" />
            <span v-if="m.texto" class="txt">{{ m.texto }}</span>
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
      <button class="btn-rejeitar" @click="store.rejeitar(c.contactId)">Rejeitar</button>
      <button class="btn-aceitar" @click="store.aceitar(c.contactId)">Aceitar conversa</button>
    </footer>
    <footer v-else-if="c.estado === 'pos'" class="faixa">
      <span>A conversa terminou. Registre o resultado para finalizar.</span>
      <button class="btn-aceitar" @click="mostrarTabulacao = true">Tabular e finalizar</button>
    </footer>
    <footer v-else-if="c.estado === 'encerrada'" class="faixa">
      <span>Conversa encerrada · {{ c.tabulacao }}</span>
    </footer>

    <footer v-else-if="gravando" class="compositor gravando">
      <button class="icone-btn lixo" title="Descartar áudio" @click="cancelarGravacao">
        <svg viewBox="0 0 24 24" width="22" height="22"><path fill="currentColor" d="M6 19a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V7H6zM19 4h-3.5l-1-1h-5l-1 1H5v2h14z" /></svg>
      </button>
      <span class="rec"><i></i> {{ duracaoLegivel(segundos) }}</span>
      <span class="dica">Gravando… máximo de {{ LIMITE_SEGUNDOS / 60 }} minutos</span>
      <button class="btn-redondo" title="Enviar áudio" @click="enviarGravacao">
        <svg viewBox="0 0 24 24" width="22" height="22"><path fill="currentColor" d="M2 21 23 12 2 3v7l15 2-15 2z" /></svg>
      </button>
    </footer>

    <footer v-else class="compositor">
      <div v-if="respondendo" class="respondendo">
        <div class="citacao">
          <strong>{{ respondendo.autor }}</strong>
          <span>{{ respondendo.texto }}</span>
        </div>
        <button class="icone-btn" title="Cancelar resposta" @click="respondendo = null">
          <svg viewBox="0 0 24 24" width="20" height="20"><path fill="currentColor" d="M19 6.4 17.6 5 12 10.6 6.4 5 5 6.4 10.6 12 5 17.6 6.4 19l5.6-5.6 5.6 5.6 1.4-1.4-5.6-5.6z" /></svg>
        </button>
      </div>
      <ul v-if="rapidasFiltradas.length" class="rapidas">
        <li v-for="r in rapidasFiltradas" :key="r.atalho" @click="usarRapida(r.texto)">
          <strong>/{{ r.atalho }}</strong> <span>{{ r.titulo }}</span>
        </li>
      </ul>
      <div v-if="mostrarEmojis" class="emojis">
        <button v-for="e in EMOJIS" :key="e" @click="inserirEmoji(e)">{{ e }}</button>
      </div>
      <button class="icone-btn" :class="{ ativo: mostrarEmojis }" title="Emojis" @click="mostrarEmojis = !mostrarEmojis">
        <svg viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" d="M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20Zm0 18a8 8 0 1 1 0-16 8 8 0 0 1 0 16Zm-3.5-9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Zm7 0a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3ZM12 17.5c2.3 0 4.3-1.4 5.1-3.5H6.9c.8 2.1 2.8 3.5 5.1 3.5Z" /></svg>
      </button>
      <button class="icone-btn" title="Anexar imagem ou documento" @click="seletorArquivo?.click()">
        <svg viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" d="M16.5 6v11.5a4 4 0 0 1-8 0V5a2.5 2.5 0 0 1 5 0v10.5a1 1 0 0 1-2 0V6H10v9.5a2.5 2.5 0 0 0 5 0V5a4 4 0 0 0-8 0v12.5a5.5 5.5 0 0 0 11 0V6z" /></svg>
      </button>
      <input ref="seletorArquivo" type="file" multiple hidden :accept="EXTENSOES_ACEITAS.join(',')" @change="escolherArquivo" />
      <input
        ref="campo"
        v-model="texto"
        class="campo"
        placeholder="Digite uma mensagem ou / para respostas rápidas"
        @keydown.enter.prevent="enviar"
        @input="store.avisarDigitando()"
      />
      <button v-if="texto.trim()" class="btn-redondo" title="Enviar" @click="enviar">
        <svg viewBox="0 0 24 24" width="22" height="22"><path fill="currentColor" d="M2 21 23 12 2 3v7l15 2-15 2z" /></svg>
      </button>
      <button v-else class="btn-redondo" title="Gravar áudio" @click="comecarGravacao">
        <svg viewBox="0 0 24 24" width="22" height="22"><path fill="currentColor" d="M12 15a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Zm5.3-3a5.3 5.3 0 0 1-10.6 0H5a7 7 0 0 0 6 6.9V22h2v-3.1a7 7 0 0 0 6-6.9z" /></svg>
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
.compositor, .faixa { display: flex; align-items: center; gap: 8px; padding: 10px 16px; background: var(--wa-cabecalho); position: relative; }
.faixa { justify-content: center; color: var(--wa-texto-sec); font-size: 14px; gap: 16px; }
.campo { flex: 1; border: 0; outline: none; border-radius: 8px; padding: 11px 14px; font-size: 15px; background: #fff; color: var(--wa-texto); }
.icone-btn { border: 0; background: transparent; color: var(--wa-icone); cursor: pointer; display: grid; place-items: center; padding: 4px; border-radius: 50%; }
.icone-btn:hover, .icone-btn.ativo { color: #54656f; background: rgba(0,0,0,.05); }
.icone-btn.lixo:hover { color: var(--ares-emergencia); }
.btn-redondo { border: 0; background: var(--wa-verde); color: #fff; width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center; cursor: pointer; flex: none; }
.gravando { justify-content: flex-start; }
.rec { display: flex; align-items: center; gap: 8px; font-size: 16px; color: var(--wa-texto); font-variant-numeric: tabular-nums; }
.rec i { width: 10px; height: 10px; border-radius: 50%; background: #e5534b; animation: piscar 1s infinite; }
@keyframes piscar { 50% { opacity: .25 } }
.dica { flex: 1; color: var(--wa-texto-sec); font-size: 13px; }
.btn-aceitar { border: 0; background: var(--wa-verde); color: #fff; border-radius: 18px; padding: 8px 18px; font-weight: 600; cursor: pointer; }
.btn-rejeitar { border: 0; background: var(--ares-emergencia); color: #fff; border-radius: 18px; padding: 8px 18px; font-weight: 600; cursor: pointer; }
.btn-rejeitar:hover { background: #c12f40; }
.btn-aceitar:disabled { opacity: .5; cursor: default; }
.btn-sec { border: 1px solid var(--wa-borda); background: #fff; border-radius: 18px; padding: 8px 18px; cursor: pointer; }
.rapidas { position: absolute; bottom: 62px; left: 16px; right: 16px; list-style: none; margin: 0; padding: 6px 0; background: #fff; border-radius: 10px; box-shadow: 0 4px 16px rgba(11,20,26,.18); z-index: 2; }
.rapidas li { padding: 9px 16px; cursor: pointer; font-size: 14px; display: flex; gap: 10px; }
.rapidas li:hover { background: var(--wa-hover); }
.rapidas strong { color: var(--wa-verde); }
.emojis { position: absolute; bottom: 62px; left: 16px; width: 360px; display: grid; grid-template-columns: repeat(9, 1fr); gap: 2px; padding: 10px; background: #fff; border-radius: 10px; box-shadow: 0 4px 16px rgba(11,20,26,.18); z-index: 2; }
.emojis button { border: 0; background: transparent; font-size: 22px; cursor: pointer; border-radius: 6px; padding: 3px 0; }
.emojis button:hover { background: var(--wa-hover); }
.balao { position: relative; }
.btn-responder { position: absolute; top: 4px; right: 4px; border: 0; background: rgba(255,255,255,.9); color: #54656f; border-radius: 50%; width: 24px; height: 24px; display: none; place-items: center; cursor: pointer; box-shadow: 0 1px 2px rgba(0,0,0,.15); }
.balao:hover .btn-responder { display: grid; }
.citacao { display: flex; flex-direction: column; gap: 1px; background: rgba(0,0,0,.05); border-left: 4px solid var(--wa-verde); border-radius: 6px; padding: 5px 10px; margin: 2px 0 6px; font-size: 13px; color: var(--wa-texto-sec); min-width: 0; }
.citacao strong { color: var(--wa-verde); font-size: 12.5px; }
.citacao span { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 420px; }
.respondendo { position: absolute; bottom: 100%; left: 0; right: 0; display: flex; align-items: center; gap: 10px; padding: 8px 16px 0; background: var(--wa-cabecalho); }
.respondendo .citacao { flex: 1; margin: 0; background: #fff; }
.modal-fundo { position: absolute; inset: 0; background: rgba(11,20,26,.35); display: grid; place-items: center; z-index: 5; }
.modal { background: #fff; border-radius: 12px; padding: 22px 26px; width: 380px; box-shadow: 0 10px 30px rgba(0,0,0,.2); }
.modal h3 { margin: 0 0 6px; font-size: 18px; color: var(--wa-texto); }
.modal p { margin: 0 0 14px; color: var(--wa-texto-sec); font-size: 14px; }
.opcao { display: flex; gap: 10px; align-items: center; padding: 7px 0; font-size: 14.5px; cursor: pointer; }
.acoes { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }
.vazio { display: grid; place-content: center; text-align: center; background: var(--wa-cabecalho); color: var(--wa-texto-sec); border-bottom: 6px solid var(--wa-verde); }
.vazio h2 { color: var(--wa-texto); font-weight: 300; font-size: 30px; margin: 0 0 8px; }
</style>
