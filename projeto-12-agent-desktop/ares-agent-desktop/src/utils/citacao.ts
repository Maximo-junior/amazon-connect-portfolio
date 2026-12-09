import type { Citacao } from '@/types/atendimento'

const LIMITE = 120

/** Monta o markdown enviado ao paciente: bloco de citacao, linha em branco e a resposta. */
export function comCitacao(texto: string, c: Citacao): string {
  const trecho = c.texto.length > LIMITE ? `${c.texto.slice(0, LIMITE)}…` : c.texto
  const linhas = trecho.split(/\r?\n/).map((l) => `> ${l}`)
  return `> **${c.autor}**\n${linhas.join('\n')}\n\n${texto}`
}

/** Separa a citacao do texto recebido, se a mensagem comecar com um bloco "> ". */
export function separarCitacao(conteudo: string): { texto: string; citacao?: Citacao } {
  const m = conteudo.match(/^((?:>[^\n]*\n?)+)\n*([\s\S]*)$/)
  if (!m) return { texto: conteudo }
  const linhas = (m[1] ?? '').split('\n').filter(Boolean).map((l) => l.replace(/^>\s?/, ''))
  const autor = (linhas[0] ?? '').match(/^\*\*(.+)\*\*$/)?.[1]
  return {
    texto: (m[2] ?? '').trim(),
    citacao: { autor: autor ?? 'Mensagem', texto: (autor ? linhas.slice(1) : linhas).join('\n') },
  }
}
