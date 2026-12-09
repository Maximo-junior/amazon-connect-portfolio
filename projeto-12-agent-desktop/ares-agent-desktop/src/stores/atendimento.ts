import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import type { Conversa, Mensagem } from '@/types/atendimento'
import { conversasMock } from '@/mocks/conversas'

export const useAtendimentoStore = defineStore('atendimento', () => {
  const conversas = ref<Conversa[]>(structuredClone(conversasMock))
  const selecionadaId = ref<string | null>(conversas.value[0]?.contactId ?? null)
  const busca = ref('')
  const inicial = conversas.value.find((c) => c.contactId === selecionadaId.value)
  if (inicial) inicial.naoLidas = 0

  const selecionada = computed(() => conversas.value.find((c) => c.contactId === selecionadaId.value) ?? null)

  const ultimaMensagem = (c: Conversa): Mensagem | undefined => c.mensagens[c.mensagens.length - 1]

  /** Emergencias primeiro, depois as mais recentes; encerradas por ultimo. */
  const ordenadas = computed(() => {
    const termo = busca.value.trim().toLowerCase()
    return conversas.value
      .filter((c) => !termo || c.paciente.nome.toLowerCase().includes(termo) || c.paciente.pacienteId.includes(termo))
      .sort((a, b) => {
        const peso = (c: Conversa) => (c.estado === 'encerrada' ? 2 : c.emergencia ? 0 : 1)
        if (peso(a) !== peso(b)) return peso(a) - peso(b)
        return (ultimaMensagem(b)?.horario ?? '').localeCompare(ultimaMensagem(a)?.horario ?? '')
      })
  })

  function selecionar(contactId: string) {
    selecionadaId.value = contactId
    const c = conversas.value.find((x) => x.contactId === contactId)
    if (c) c.naoLidas = 0
  }

  function aceitar(contactId: string) {
    const c = conversas.value.find((x) => x.contactId === contactId)
    if (!c || c.estado !== 'aguardando') return
    c.estado = 'ativa'
    c.mensagens.push({ id: crypto.randomUUID(), autor: 'sistema', texto: 'Ana entrou na conversa', horario: new Date().toISOString() })
  }

  /** No modo mock, simula o ciclo enviada -> entregue -> lida que o ChatJS entrega de verdade. */
  function enviar(texto: string) {
    const c = selecionada.value
    if (!c || c.estado !== 'ativa' || !texto.trim()) return
    const msg: Mensagem = { id: crypto.randomUUID(), autor: 'atendente', texto: texto.trim(), horario: new Date().toISOString(), status: 'enviando' }
    c.mensagens.push(msg)
    const atualizar = (status: Mensagem['status'], ms: number) =>
      setTimeout(() => {
        const alvo = c.mensagens.find((m) => m.id === msg.id)
        if (alvo) alvo.status = status
      }, ms)
    atualizar('enviada', 300)
    atualizar('entregue', 900)
    atualizar('lida', 2200)
  }

  function encerrar(contactId: string, tabulacao: string) {
    const c = conversas.value.find((x) => x.contactId === contactId)
    if (!c) return
    c.estado = 'encerrada'
    c.tabulacao = tabulacao
    c.pacienteDigitando = false
    c.mensagens.push({ id: crypto.randomUUID(), autor: 'sistema', texto: `Conversa encerrada · ${tabulacao}`, horario: new Date().toISOString() })
  }

  return { conversas, selecionadaId, selecionada, busca, ordenadas, ultimaMensagem, selecionar, aceitar, enviar, encerrar }
})
