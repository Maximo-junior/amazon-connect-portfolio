/** localStorage pode estar indisponivel (modo restrito, cota cheia): nunca deixa a tela quebrar. */
export function ler<T>(chave: string, padrao: T): T {
  try {
    const bruto = localStorage.getItem(chave)
    return bruto ? (JSON.parse(bruto) as T) : padrao
  } catch {
    return padrao
  }
}

export function gravar(chave: string, valor: unknown) {
  try {
    localStorage.setItem(chave, JSON.stringify(valor))
  } catch {
    /* sem persistencia: a etiqueta vale so ate recarregar */
  }
}
