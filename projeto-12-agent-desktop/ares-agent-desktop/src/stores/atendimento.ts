import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'
import type { Citacao, Conversa, Etiqueta, Mensagem, RespostaRapida, StatusEntrega } from '@/types/atendimento'
import { gravar, ler } from '@/utils/armazenamento'
import { comCitacao } from '@/utils/citacao'
import { tipoDoArquivo, validarArquivo } from '@/utils/anexos'
import type { AdaptadorAtendimento } from '@/services/adaptador'
import { conversasMock, respostasRapidasMock } from '@/mocks/conversas'

export type Modo = 'mock' | 'connect'
const ORDEM_STATUS: StatusEntrega[] = ['enviando', 'enviada', 'entregue', 'lida']

/** Erros do Streams chegam como objeto ou JSON; mostra so a mensagem, sem pilha. */
function mensagemErro(e: unknown): string {
  if (e instanceof Error) return e.message
  if (typeof e === 'string') {
    try {
      return (JSON.parse(e) as { message?: string }).message ?? e
    } catch {
      return e
    }
  }
  return (e as { message?: string })?.message ?? 'erro desconhecido'
}

export const useAtendimentoStore = defineStore('atendimento', () => {
  const modo: Modo = import.meta.env.VITE_MODO === 'connect' ? 'connect' : 'mock'
  const conversas = ref<Conversa[]>(modo === 'mock' ? structuredClone(conversasMock) : [])
  const selecionadaId = ref<string | null>(conversas.value[0]?.contactId ?? null)
  const busca = ref('')
  const agente = ref({ nome: modo === 'mock' ? 'Ana Ribeiro' : '', estado: modo === 'mock' ? 'Disponível' : 'Conectando ao Amazon Connect…', disponivel: modo === 'mock' })
  const erroConexao = ref<string | null>(null)
  let adaptador: AdaptadorAtendimento | null = null
  const timersDigitando = new Map<string, ReturnType<typeof setTimeout>>()

  // ---------- etiquetas ----------
  const ETIQUETAS_PADRAO: Etiqueta[] = [
    { id: 'remarcacao', nome: 'Remarcação', cor: '#00a884' },
    { id: 'preparo', nome: 'Dúvida de preparo', cor: '#53bdeb' },
    { id: 'resultado', nome: 'Resultado atrasado', cor: '#ffbc38' },
    { id: 'financeiro', nome: 'Financeiro', cor: '#7f66ff' },
  ]
  const etiquetas = ref<Etiqueta[]>(ler('ares.etiquetas', ETIQUETAS_PADRAO))
  const etiquetasPorConversa = ref<Record<string, string[]>>(
    ler<Record<string, string[]>>('ares.etiquetasConversa', modo === 'mock' ? { 'mock-0001': ['remarcacao'], 'mock-0003': ['preparo'] } : {}),
  )
  const filtroEtiqueta = ref<string | null>(null)
  watch(etiquetas, (v) => gravar('ares.etiquetas', v), { deep: true })
  watch(etiquetasPorConversa, (v) => gravar('ares.etiquetasConversa', v), { deep: true })

  const etiquetasDe = (contactId: string): Etiqueta[] =>
    (etiquetasPorConversa.value[contactId] ?? []).map((id) => etiquetas.value.find((e) => e.id === id)).filter((e): e is Etiqueta => !!e)

  function alternarEtiqueta(contactId: string, etiquetaId: string) {
    const atuais = etiquetasPorConversa.value[contactId] ?? []
    etiquetasPorConversa.value[contactId] = atuais.includes(etiquetaId) ? atuais.filter((x) => x !== etiquetaId) : [...atuais, etiquetaId]
  }

  function criarEtiqueta(nome: string, cor: string): Etiqueta | null {
    const limpo = nome.trim().slice(0, 30)
    if (!limpo) return null
    const existente = etiquetas.value.find((e) => e.nome.toLowerCase() === limpo.toLowerCase())
    if (existente) return existente
    const nova = { id: crypto.randomUUID(), nome: limpo, cor }
    etiquetas.value.push(nova)
    return nova
  }

  function apagarEtiqueta(etiquetaId: string) {
    etiquetas.value = etiquetas.value.filter((e) => e.id !== etiquetaId)
    for (const k of Object.keys(etiquetasPorConversa.value))
      etiquetasPorConversa.value[k] = (etiquetasPorConversa.value[k] ?? []).filter((x) => x !== etiquetaId)
    if (filtroEtiqueta.value === etiquetaId) filtroEtiqueta.value = null
  }

  const inicial = conversas.value.find((c) => c.contactId === selecionadaId.value)
  if (inicial) inicial.naoLidas = 0

  const selecionada = computed(() => conversas.value.find((c) => c.contactId === selecionadaId.value) ?? null)
  const ultimaMensagem = (c: Conversa): Mensagem | undefined => c.mensagens[c.mensagens.length - 1]
  const achar = (contactId: string) => conversas.value.find((c) => c.contactId === contactId)

  /** Emergencias primeiro, depois as mais recentes; encerradas por ultimo. */
  const ordenadas = computed(() => {
    const termo = busca.value.trim().toLowerCase()
    return conversas.value
      .filter((c) => !termo || c.paciente.nome.toLowerCase().includes(termo) || c.paciente.pacienteId.includes(termo))
      .filter((c) => !filtroEtiqueta.value || (etiquetasPorConversa.value[c.contactId] ?? []).includes(filtroEtiqueta.value))
      .sort((a, b) => {
        const peso = (c: Conversa) => (c.estado === 'encerrada' ? 2 : c.emergencia ? 0 : 1)
        if (peso(a) !== peso(b)) return peso(a) - peso(b)
        return (ultimaMensagem(b)?.horario ?? '').localeCompare(ultimaMensagem(a)?.horario ?? '')
      })
  })

  // ---------- usado pela tela ----------
  function selecionar(contactId: string) {
    selecionadaId.value = contactId
    const c = achar(contactId)
    if (c) c.naoLidas = 0
  }

  function aceitar(contactId: string) {
    const c = achar(contactId)
    if (!c || c.estado !== 'aguardando') return
    if (adaptador) {
      adaptador.aceitar(contactId).catch((e) => (erroConexao.value = `Não foi possível aceitar: ${mensagemErro(e)}`))
      return
    }
    c.estado = 'ativa'
    c.mensagens.push({ id: crypto.randomUUID(), autor: 'sistema', texto: 'Ana entrou na conversa', horario: new Date().toISOString() })
  }

  function rejeitar(contactId: string) {
    const c = achar(contactId)
    if (!c || c.estado !== 'aguardando') return
    if (adaptador) adaptador.rejeitar(contactId).catch((e) => (erroConexao.value = `Não foi possível rejeitar: ${mensagemErro(e)}`))
    removerConversa(contactId)
  }

  function enviar(texto: string, citacao?: Citacao) {
    const c = selecionada.value
    if (!c || c.estado !== 'ativa' || !texto.trim()) return
    const msg: Mensagem = { id: `local-${crypto.randomUUID()}`, autor: 'atendente', texto: texto.trim(), horario: new Date().toISOString(), status: 'enviando', citacao }
    c.mensagens.push(msg)
    if (adaptador) {
      adaptador
        .enviar(c.contactId, citacao ? comCitacao(msg.texto, citacao) : msg.texto, !!citacao)
        .then((id) => {
          const alvo = c.mensagens.find((m) => m.id === msg.id)
          // o eco da propria mensagem pode ter chegado antes pelo WebSocket
          if (alvo && !c.mensagens.some((m) => m.id === id)) alvo.id = id
          else if (alvo) c.mensagens.splice(c.mensagens.indexOf(alvo), 1)
          atualizarStatus(c.contactId, id, 'enviada')
        })
        .catch(() => (erroConexao.value = 'A mensagem não foi enviada. Verifique a conexão.'))
      return
    }
    // modo mock: simula o ciclo que o ChatJS entrega de verdade
    const passo = (status: StatusEntrega, ms: number) => setTimeout(() => atualizarStatus(c.contactId, msg.id, status), ms)
    passo('enviada', 300)
    passo('entregue', 900)
    passo('lida', 2200)
  }

  /** Envia imagem, documento ou audio gravado. A previa usa um blob local ate o Connect confirmar. */
  function enviarAnexo(arquivo: File, duracao?: number) {
    const c = selecionada.value
    if (!c || c.estado !== 'ativa') return
    const erro = validarArquivo(arquivo)
    if (erro) {
      erroConexao.value = erro
      return
    }
    const msg: Mensagem = {
      id: `local-${crypto.randomUUID()}`, autor: 'atendente', texto: '', horario: new Date().toISOString(), status: 'enviando',
      anexo: { nome: arquivo.name, mime: arquivo.type, tipo: tipoDoArquivo(arquivo.name, arquivo.type), tamanho: arquivo.size, url: URL.createObjectURL(arquivo), duracao },
    }
    c.mensagens.push(msg)
    if (adaptador) {
      adaptador.enviarAnexo(c.contactId, arquivo).catch((e) => {
        erroConexao.value = `O anexo não foi enviado: ${String(e)}`
        c.mensagens.splice(c.mensagens.indexOf(msg), 1)
      })
      return
    }
    const passo = (status: StatusEntrega, ms: number) => setTimeout(() => atualizarStatus(c.contactId, msg.id, status), ms)
    passo('enviada', 500)
    passo('entregue', 1200)
    passo('lida', 2500)
  }

  /** URL assinada do Connect expira rapido: so e pedida quando o anexo aparece na tela. */
  async function carregarUrlAnexo(contactId: string, mensagemId: string) {
    const m = achar(contactId)?.mensagens.find((x) => x.id === mensagemId)
    if (!m?.anexo?.attachmentId || m.anexo.url || !adaptador) return
    try {
      m.anexo.url = await adaptador.urlAnexo(contactId, m.anexo.attachmentId)
    } catch {
      erroConexao.value = 'Não foi possível abrir o anexo.'
    }
  }

  /** Quick responses: no modo connect vem do Connect (AR_QR_* do P10); no mock, da lista ficticia. */
  async function buscarRespostasRapidas(consulta: string): Promise<RespostaRapida[]> {
    const c = selecionada.value
    if (adaptador && c) {
      try {
        return await adaptador.buscarRespostasRapidas(consulta, c.contactId)
      } catch {
        erroConexao.value = 'Não foi possível buscar as respostas rápidas do Connect.'
        return []
      }
    }
    const q = consulta.toLowerCase()
    return respostasRapidasMock.filter((r) => r.atalho.includes(q) || r.titulo.toLowerCase().includes(q))
  }

  function avisarDigitando() {
    const c = selecionada.value
    if (adaptador && c?.estado === 'ativa') adaptador.avisarDigitando(c.contactId)
  }

  function encerrar(contactId: string, tabulacao: string) {
    const c = achar(contactId)
    if (!c) return
    c.tabulacao = tabulacao
    if (adaptador) adaptador.encerrar(contactId).catch((e) => (erroConexao.value = `Não foi possível encerrar: ${String(e)}`))
    // como no WhatsApp Web da empresa: conversa finalizada sai da fila de trabalho da atendente
    removerConversa(contactId)
  }

  function removerConversa(contactId: string) {
    const i = conversas.value.findIndex((x) => x.contactId === contactId)
    if (i < 0) return
    conversas.value.splice(i, 1)
    delete etiquetasPorConversa.value[contactId]
    if (selecionadaId.value === contactId) selecionadaId.value = ordenadas.value[0]?.contactId ?? null
  }

  const ficarDisponivel = () => adaptador?.ficarDisponivel()
  const ficarOffline = () => adaptador?.ficarOffline()

  // ---------- usado pelo adaptador do Connect ----------
  function registrarAdaptador(a: AdaptadorAtendimento) {
    adaptador = a
  }

  function definirAgente(nome: string, estado: string, disponivel: boolean) {
    agente.value = { nome, estado, disponivel }
  }

  function upsertConversa(nova: Omit<Conversa, 'mensagens' | 'naoLidas' | 'pacienteDigitando'>) {
    const c = achar(nova.contactId)
    if (c) {
      Object.assign(c, { ...nova, estado: c.estado === 'encerrada' ? 'encerrada' : nova.estado, tabulacao: c.tabulacao })
      return
    }
    conversas.value.push({ ...nova, mensagens: [], naoLidas: 0, pacienteDigitando: false })
    if (!selecionadaId.value) selecionadaId.value = nova.contactId
  }

  function definirEstado(contactId: string, estado: Conversa['estado']) {
    const c = achar(contactId)
    if (c && c.estado !== 'encerrada') c.estado = estado
  }

  function definirMensagens(contactId: string, mensagens: Mensagem[]) {
    const c = achar(contactId)
    if (c) c.mensagens = mensagens
  }

  function receberMensagem(contactId: string, m: Mensagem) {
    const c = achar(contactId)
    if (!c || c.mensagens.some((x) => x.id === m.id)) return
    if (m.autor === 'atendente') {
      const pendente = c.mensagens.find((x) =>
        x.status === 'enviando' && (m.anexo ? x.anexo?.nome === m.anexo.nome : !x.anexo && x.texto === m.texto))
      if (pendente) {
        pendente.id = m.id
        pendente.status = 'enviada'
        if (pendente.anexo && m.anexo) pendente.anexo.attachmentId = m.anexo.attachmentId
        return
      }
    }
    c.mensagens.push(m)
    if (m.autor === 'paciente') {
      c.pacienteDigitando = false
      if (selecionadaId.value !== contactId) c.naoLidas += 1
    }
  }

  function atualizarStatus(contactId: string, mensagemId: string, status: StatusEntrega) {
    const m = achar(contactId)?.mensagens.find((x) => x.id === mensagemId)
    if (m && ORDEM_STATUS.indexOf(status) > ORDEM_STATUS.indexOf(m.status ?? 'enviando')) m.status = status
  }

  function pacienteDigitou(contactId: string) {
    const c = achar(contactId)
    if (!c) return
    c.pacienteDigitando = true
    clearTimeout(timersDigitando.get(contactId))
    timersDigitando.set(contactId, setTimeout(() => (c.pacienteDigitando = false), 4000))
  }

  return {
    etiquetas, filtroEtiqueta, etiquetasDe, alternarEtiqueta, criarEtiqueta, apagarEtiqueta,
    modo, conversas, selecionadaId, selecionada, busca, ordenadas, agente, erroConexao, ultimaMensagem,
    selecionar, aceitar, rejeitar, enviar, enviarAnexo, buscarRespostasRapidas, carregarUrlAnexo, avisarDigitando, encerrar, ficarDisponivel, ficarOffline,
    registrarAdaptador, definirAgente, upsertConversa, removerConversa, definirEstado, definirMensagens, receberMensagem, atualizarStatus, pacienteDigitou,
  }
})
