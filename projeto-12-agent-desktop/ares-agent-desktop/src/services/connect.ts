/**
 * Adaptador do Amazon Connect: Streams (login, agente, contatos) + ChatJS (mensagens).
 * A ordem dos imports importa: Streams antes do ChatJS.
 * As bibliotecas tipam parte da sessao de chat como `any`; por isso este arquivo usa tipos soltos.
 */
/* eslint-disable @typescript-eslint/no-explicit-any */
import 'amazon-connect-streams'
import 'amazon-connect-chatjs'
import type { AutorMensagem, Conversa, Idioma, Mensagem } from '@/types/atendimento'
import { tipoDoArquivo } from '@/utils/anexos'
import { separarCitacao } from '@/utils/citacao'
import type { useAtendimentoStore } from '@/stores/atendimento'
import type { AdaptadorAtendimento } from './adaptador'

type Store = ReturnType<typeof useAtendimentoStore>
const C = (globalThis as any).connect

const TIPO_DIGITANDO = 'application/vnd.amazonaws.connect.event.typing'
const EVENTO_ENTROU = 'application/vnd.amazonaws.connect.event.participant.joined'
const EVENTO_SAIU = 'application/vnd.amazonaws.connect.event.participant.left'

const contatos = new Map<string, any>()
const sessoes = new Map<string, any>()
const ultimoDigitando = new Map<string, number>()
let agenteAtual: any = null

function autor(role: string, nome?: string): AutorMensagem {
  if (role === 'CUSTOMER') return 'paciente'
  if (role === 'AGENT') return 'atendente'
  // mensagens automaticas da fila chegam como SYSTEM_MESSAGE; o resto do SYSTEM e a recepcionista e o fluxo
  if (role === 'SYSTEM' && nome === 'SYSTEM_MESSAGE') return 'sistema'
  return 'bot'
}

/** Converte um item da transcricao do Connect na mensagem que a tela entende. */
function paraMensagem(item: any): Mensagem | null {
  if (!item?.Id) return null
  const horario = item.AbsoluteTime ?? new Date().toISOString()
  if (item.Type === 'EVENT') {
    if (item.ContentType === EVENTO_ENTROU && item.ParticipantRole !== 'CUSTOMER')
      return { id: item.Id, autor: 'sistema', texto: `${item.DisplayName ?? 'Atendente'} entrou na conversa`, horario }
    if (item.ContentType === EVENTO_SAIU)
      return { id: item.Id, autor: 'sistema', texto: `${item.DisplayName ?? 'Participante'} saiu da conversa`, horario }
    return null
  }
  if (item.Type === 'ATTACHMENT') {
    const a = item.Attachments?.[0]
    if (!a) return null
    const m: Mensagem = {
      id: item.Id, autor: autor(item.ParticipantRole, item.DisplayName), texto: '', horario,
      anexo: { attachmentId: a.AttachmentId, nome: a.AttachmentName, mime: a.ContentType, tipo: tipoDoArquivo(a.AttachmentName ?? '', a.ContentType ?? '') },
    }
    if (m.autor === 'atendente') m.status = 'enviada'
    return m
  }
  if (item.Type !== 'MESSAGE') return null
  const bruto = typeof item.Content === 'string' && item.ContentType?.startsWith('text/') ? item.Content : '[mensagem interativa]'
  const { texto, citacao } = separarCitacao(bruto)
  const m: Mensagem = { id: item.Id, autor: autor(item.ParticipantRole, item.DisplayName), texto, horario, citacao }
  if (m.autor === 'atendente') {
    const recibos = item.MessageMetadata?.Receipts ?? []
    m.status = recibos.some((r: any) => r.ReadTimestamp) ? 'lida' : recibos.some((r: any) => r.DeliveredTimestamp) ? 'entregue' : 'enviada'
  }
  return m
}

/** Monta a conversa a partir dos atributos que o fluxo e a recepcionista do P11 gravam no contato. */
function paraConversa(contact: any, estado: Conversa['estado']): Omit<Conversa, 'mensagens' | 'naoLidas' | 'pacienteDigitando'> {
  const attrs = contact.getAttributes?.() ?? {}
  const v = (k: string): string => attrs[k]?.value ?? ''
  const emergencia = ['true', 'sim', 'yes', '1'].includes(v('emergencia').toLowerCase())
  const idioma: Idioma = v('idioma') === 'en_US' ? 'en_US' : 'pt_BR'
  return {
    contactId: contact.getContactId(),
    paciente: { nome: v('primeiroNome') || 'Paciente', pacienteId: v('pacienteId') || '—' },
    motivoContato: v('motivoContato') || 'NAO_INFORMADO',
    emergencia,
    idioma,
    resumoIA: v('resumoIA') || 'Sem resumo da recepção.',
    casoAberto: v('casoId') || null,
    estado,
  }
}

/** null = contato que nao da mais para atender (perdido, rejeitado ou com erro). */
function estadoDe(contact: any): Conversa['estado'] | null {
  const t = contact.getStatus?.().type
  if (t === C.ContactStateType.CONNECTED) return 'ativa'
  if (t === C.ContactStateType.ENDED) return 'pos'
  if ([C.ContactStateType.MISSED, C.ContactStateType.REJECTED, C.ContactStateType.ERROR].includes(t)) return null
  return 'aguardando'
}

/** Contato perdido (a oferta expirou) ou com erro: tira da tela e limpa no Connect para liberar a vaga. */
function descartar(contact: any, store: Store) {
  const id = contact.getContactId()
  store.removerConversa(id)
  try {
    contact.clear({ success: () => undefined, failure: () => undefined })
  } catch {
    /* ja foi limpo */
  }
}

async function abrirSessao(contact: any, store: Store) {
  const id = contact.getContactId()
  if (sessoes.has(id)) return
  const sessao = await contact.getAgentConnection().getMediaController()
  if (!sessao) return
  sessoes.set(id, sessao)
  sessao.onMessage((e: any) => {
    const m = paraMensagem(e.data)
    if (m) store.receberMensagem(id, m)
  })
  sessao.onTyping((e: any) => {
    if (e.data?.ParticipantRole === 'CUSTOMER') store.pacienteDigitou(id)
  })
  sessao.onEnded(() => store.definirEstado(id, 'pos'))
  sessao.onReadReceipt((e: any) => store.atualizarStatus(id, e.data?.MessageMetadata?.MessageId, 'lida'))
  sessao.onDeliveredReceipt((e: any) => store.atualizarStatus(id, e.data?.MessageMetadata?.MessageId, 'entregue'))
  const resp = await sessao.getTranscript({ maxResults: 100, sortOrder: 'ASCENDING' })
  const itens: any[] = resp?.data?.Transcript ?? []
  store.definirMensagens(id, itens.map(paraMensagem).filter((m): m is Mensagem => m !== null))
}

function observarContato(contact: any, store: Store) {
  if (contact.getType() !== C.ContactType.CHAT) return
  const id = contact.getContactId()
  contatos.set(id, contact)
  const estado = estadoDe(contact)
  if (estado === null) {
    descartar(contact, store)
    return
  }
  store.upsertConversa(paraConversa(contact, estado))
  // ativa ou em pos-atendimento: carrega a transcricao (apos um F5, a conversa nao volta vazia)
  if (estado !== 'aguardando') abrirSessao(contact, store).catch(console.error)

  contact.onConnecting(() => store.upsertConversa(paraConversa(contact, 'aguardando')))
  // a oferta expirou sem resposta: o Connect devolve o chat para a fila
  contact.onMissed(() => descartar(contact, store))
  contact.onAccepted(() => abrirSessao(contact, store).catch(console.error))
  contact.onConnected(() => {
    store.upsertConversa(paraConversa(contact, 'ativa'))
    abrirSessao(contact, store).catch(console.error)
  })
  // paciente saiu ou a conversa caiu: o contato vai para After Contact Work e ocupa a vaga de chat da atendente
  // ate ser finalizado (clear). Por isso a tela pede a tabulacao em vez de sumir com a conversa.
  contact.onEnded(() => store.definirEstado(id, 'pos'))
  contact.onACW(() => store.definirEstado(id, 'pos'))
  contact.onDestroy(() => {
    sessoes.delete(id)
    contatos.delete(id)
    store.removerConversa(id) // finalizado em outro lugar (ex.: CCP nativo) tambem sai da lista
  })
}

const promessa = (fn: (cb: { success: () => void; failure: (e: unknown) => void }) => void) =>
  new Promise<void>((resolve, reject) => fn({ success: () => resolve(), failure: (e) => reject(e) }))

export function iniciarConnect(container: HTMLElement, store: Store) {
  const url = (import.meta.env.VITE_CONNECT_URL ?? '').replace(/\/$/, '')
  const region = import.meta.env.VITE_AWS_REGION ?? 'us-east-1'
  if (!url) {
    store.erroConexao = 'VITE_CONNECT_URL não definido no .env.local'
    return
  }

  C.core.initCCP(container, {
    ccpUrl: `${url}/ccp-v2/`,
    loginPopup: true,
    loginPopupAutoClose: true,
    region,
    softphone: { allowFramedSoftphone: false },
    pageOptions: { enableAudioDeviceSettings: false, enablePhoneTypeSettings: false },
  })
  C.ChatSession.setGlobalConfig({ region })
  C.core.onAuthFail(() => (store.erroConexao = 'Falha no login do Connect. Faça login na janela que abriu.'))
  C.core.onAccessDenied(() => (store.erroConexao = 'Usuário sem permissão de CCP no security profile.'))

  C.agent((agent: any) => {
    agenteAtual = agent
    store.erroConexao = null
    const atualizar = () => {
      const st = agent.getState()
      store.definirAgente(agent.getName(), st.name, st.type === C.AgentStateType.ROUTABLE)
    }
    atualizar()
    agent.onStateChange(atualizar)
  })
  C.contact((contact: any) => observarContato(contact, store))

  const adaptador: AdaptadorAtendimento = {
    async aceitar(id) {
      const contact = contatos.get(id)
      if (!contact || estadoDe(contact) !== 'aguardando') {
        if (contact) descartar(contact, store)
        throw new Error('a oferta deste chat expirou; ele voltou para a fila')
      }
      await promessa((cb) => contact.accept(cb))
    },
    // o chat volta para a fila e o Connect oferece a outro atendente disponivel
    async rejeitar(id) {
      const contact = contatos.get(id)
      if (!contact || estadoDe(contact) !== 'aguardando') {
        if (contact) descartar(contact, store)
        return
      }
      await promessa((cb) => contact.reject(cb))
    },
    async enviar(id, texto, markdown) {
      const sessao = sessoes.get(id)
      if (!sessao) throw new Error('sessão de chat não aberta')
      const r = await sessao.sendMessage({ contentType: markdown ? 'text/markdown' : 'text/plain', message: texto })
      return r?.data?.Id ?? `sem-id-${Date.now()}`
    },
    async buscarRespostasRapidas(consulta, id) {
      // busca nativa do Streams para CCP customizado (respeita o routing profile da atendente)
      const r = await C.QuickResponses.searchQuickResponses({ query: consulta, contactId: id, debounceMS: 250 })
      return (r?.results ?? []).map((q: any) => ({
        atalho: q.shortcutKey || q.name,
        titulo: q.name,
        texto: q.contents?.plainText?.content ?? q.contents?.markdown?.content ?? '',
      }))
    },
    async enviarAnexo(id, arquivo) {
      const sessao = sessoes.get(id)
      if (!sessao) throw new Error('sessão de chat não aberta')
      await sessao.sendAttachment({ attachment: arquivo })
    },
    async urlAnexo(id, attachmentId) {
      const sessao = sessoes.get(id)
      if (!sessao) throw new Error('sessão de chat não aberta')
      return await sessao.getAttachmentURL({ attachmentId }) // URL assinada de curta duracao
    },
    avisarDigitando(id) {
      const agora = Date.now()
      if (agora - (ultimoDigitando.get(id) ?? 0) < 3000) return
      ultimoDigitando.set(id, agora)
      sessoes.get(id)?.sendEvent({ contentType: TIPO_DIGITANDO }).catch(() => undefined)
    },
    async encerrar(id) {
      const contact = contatos.get(id)
      if (!contact) return
      if (estadoDe(contact) !== 'pos') await promessa((cb) => contact.getAgentConnection().destroy(cb))
      await promessa((cb) => contact.clear(cb)) // sai do After Contact Work
    },
    ficarDisponivel() {
      const st = agenteAtual?.getAgentStates().find((s: any) => s.type === C.AgentStateType.ROUTABLE)
      if (st) agenteAtual.setState(st)
    },
    ficarOffline() {
      const st = agenteAtual?.getAgentStates().find((s: any) => s.type === C.AgentStateType.OFFLINE)
      if (st) agenteAtual.setState(st)
    },
  }
  store.registrarAdaptador(adaptador)
}
