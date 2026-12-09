import type { RespostaRapida } from '@/types/atendimento'

/** Contrato entre a tela e a origem dos dados. O modo mock nao usa adaptador. */
export interface AdaptadorAtendimento {
  aceitar(contactId: string): Promise<void>
  rejeitar(contactId: string): Promise<void>
  enviar(contactId: string, texto: string, markdown?: boolean): Promise<string> // devolve o Id da mensagem
  buscarRespostasRapidas(consulta: string, contactId: string): Promise<RespostaRapida[]>
  enviarAnexo(contactId: string, arquivo: File): Promise<void>
  urlAnexo(contactId: string, attachmentId: string): Promise<string>
  avisarDigitando(contactId: string): void
  encerrar(contactId: string): Promise<void>
  ficarDisponivel(): void
  ficarOffline(): void
}
