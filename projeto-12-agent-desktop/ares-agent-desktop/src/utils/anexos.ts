import type { TipoAnexo } from '@/types/atendimento'

// Tipos aceitos por padrao em anexos de chat do Amazon Connect (feature specifications, dez/2026).
export const EXTENSOES_ACEITAS = [
  '.csv', '.doc', '.docx', '.heic', '.jfif', '.jpeg', '.jpg', '.mov', '.mp4',
  '.pdf', '.png', '.ppt', '.pptx', '.rtf', '.txt', '.wav', '.xls', '.xlsx',
]
export const TAMANHO_MAXIMO = 20 * 1024 * 1024 // limite padrao: 20 MB

export function tipoDoArquivo(nome: string, mime: string): TipoAnexo {
  if (mime.startsWith('image/') || /\.(jpe?g|png|jfif|heic)$/i.test(nome)) return 'imagem'
  if (mime.startsWith('audio/') || /\.wav$/i.test(nome)) return 'audio'
  return 'documento'
}

export function validarArquivo(arquivo: File): string | null {
  const ext = arquivo.name.slice(arquivo.name.lastIndexOf('.')).toLowerCase()
  if (!EXTENSOES_ACEITAS.includes(ext)) return `O tipo ${ext} não é aceito pelo chat do Connect.`
  if (arquivo.size > TAMANHO_MAXIMO) return 'O arquivo passa de 20 MB, o limite do chat.'
  return null
}

export function tamanhoLegivel(bytes?: number): string {
  if (!bytes) return ''
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export function duracaoLegivel(segundos?: number): string {
  if (segundos === undefined || !isFinite(segundos)) return '0:00'
  const s = Math.max(0, Math.round(segundos))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}
