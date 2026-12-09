export type Idioma = 'pt_BR' | 'en_US'
export type AutorMensagem = 'paciente' | 'atendente' | 'bot' | 'sistema'
export type StatusEntrega = 'enviando' | 'enviada' | 'entregue' | 'lida'
// pos = paciente ou atendente saiu e falta a tabulacao (After Contact Work no Connect)
export type EstadoConversa = 'aguardando' | 'ativa' | 'pos' | 'encerrada'

export type TipoAnexo = 'imagem' | 'audio' | 'documento'

export interface Anexo {
  attachmentId?: string // id no Connect; ausente enquanto o envio nao termina
  nome: string
  mime: string
  tipo: TipoAnexo
  tamanho?: number
  url?: string // blob local (envio) ou URL assinada de curta duracao (recebido)
  duracao?: number // segundos, para audio gravado na tela
}

export interface Mensagem {
  id: string
  autor: AutorMensagem
  texto: string
  horario: string // ISO 8601
  status?: StatusEntrega // so para mensagens da atendente
  anexo?: Anexo
  citacao?: Citacao
}

/** Resposta a uma mensagem especifica. O Connect nao liga mensagens entre si: a citacao viaja como markdown. */
export interface Citacao {
  autor: string
  texto: string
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

/** Etiqueta no estilo WhatsApp Business. No P12 fica salva no navegador; no P13 vai para o contato via API. */
export interface Etiqueta {
  id: string
  nome: string
  cor: string
}
