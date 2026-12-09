export type Idioma = 'pt_BR' | 'en_US'
export type AutorMensagem = 'paciente' | 'atendente' | 'bot' | 'sistema'
export type StatusEntrega = 'enviando' | 'enviada' | 'entregue' | 'lida'
export type EstadoConversa = 'aguardando' | 'ativa' | 'encerrada'

export interface Mensagem {
  id: string
  autor: AutorMensagem
  texto: string
  horario: string // ISO 8601
  status?: StatusEntrega // so para mensagens da atendente
}

export interface Paciente {
  nome: string
  pacienteId: string
}

/** Uma conversa espelha um contato de chat do Amazon Connect. */
export interface Conversa {
  contactId: string
  paciente: Paciente
  motivoContato: string
  emergencia: boolean
  idioma: Idioma
  resumoIA: string
  casoAberto: string | null
  estado: EstadoConversa
  naoLidas: number
  pacienteDigitando: boolean
  mensagens: Mensagem[]
  tabulacao?: string
}

export interface RespostaRapida {
  atalho: string
  titulo: string
  texto: string // aceita {{primeiroNome}}
}
