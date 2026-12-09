const CORES = ['#00a884', '#53bdeb', '#7f66ff', '#f15c6d', '#ffbc38', '#25d366', '#8696a0']

export function iniciais(nome: string): string {
  const partes = nome.trim().split(/\s+/)
  return ((partes[0]?.[0] ?? '') + (partes.length > 1 ? (partes[partes.length - 1]?.[0] ?? '') : '')).toUpperCase()
}

export function corAvatar(chave: string): string {
  let soma = 0
  for (const ch of chave) soma += ch.charCodeAt(0)
  return CORES[soma % CORES.length] ?? '#00a884'
}

export function hora(iso?: string): string {
  const d = iso ? new Date(iso) : null
  return d && !isNaN(d.getTime()) ? d.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' }) : ''
}

export function primeiroNome(nome: string): string {
  return nome.trim().split(/\s+/)[0] ?? nome
}

export const rotuloIdioma: Record<string, string> = { pt_BR: 'PT', en_US: 'EN' }

export const rotuloMotivo: Record<string, string> = {
  AGENDAMENTO: 'Agendamento',
  PREPARO_EXAME: 'Preparo de exame',
  FINANCEIRO: 'Financeiro',
  EMERGENCIA_MEDICA: 'Emergência médica',
  SAUDE_MENTAL: 'Saúde mental',
  OUTRO: 'Outro',
  NAO_INFORMADO: 'Não informado',
}
