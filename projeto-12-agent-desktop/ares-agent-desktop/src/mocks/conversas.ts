// Dados 100% ficticios para desenhar a tela antes de ligar ao Amazon Connect.
import type { Conversa, RespostaRapida } from '@/types/atendimento'

const hoje = new Date()
const h = (horas: number, minutos: number) => {
  const d = new Date(hoje)
  d.setHours(horas, minutos, 0, 0)
  return d.toISOString()
}

export const conversasMock: Conversa[] = [
  {
    contactId: 'mock-0001',
    paciente: { nome: 'Carlos Eduardo', pacienteId: '1001' },
    motivoContato: 'AGENDAMENTO',
    emergencia: false,
    idioma: 'pt_BR',
    resumoIA: 'Paciente deseja remarcar um exame de sangue para a próxima semana.',
    casoAberto: null,
    estado: 'ativa',
    naoLidas: 2,
    pacienteDigitando: false,
    mensagens: [
      { id: 'm1', autor: 'bot', texto: 'Olá! Boas-vindas à Ares Saúde. Como posso ajudar?', horario: h(9, 12) },
      { id: 'm2', autor: 'paciente', texto: 'quero remarcar meu exame, meu código é 1001', horario: h(9, 13) },
      { id: 'm3', autor: 'bot', texto: 'Certo! Vou te passar para um atendente, que vai continuar daqui.', horario: h(9, 13) },
      { id: 'm4', autor: 'sistema', texto: 'Ana entrou na conversa', horario: h(9, 14) },
      { id: 'm5', autor: 'atendente', texto: 'Oi, Carlos! Sou a Ana. Vou te ajudar a remarcar.', horario: h(9, 14), status: 'lida' },
      { id: 'm6', autor: 'paciente', texto: 'Pode ser na terça de manhã?', horario: h(9, 15) },
      { id: 'm7', autor: 'paciente', texto: 'De preferência antes das 10h', horario: h(9, 15) },
    ],
  },
  {
    contactId: 'mock-0002',
    paciente: { nome: 'Beatriz Lima', pacienteId: '1003' },
    motivoContato: 'EMERGENCIA_MEDICA',
    emergencia: true,
    idioma: 'pt_BR',
    resumoIA: 'Relatou dor no peito. Recebeu a orientação fixa do SAMU 192 antes da transferência.',
    casoAberto: 'ARES-000123',
    estado: 'aguardando',
    naoLidas: 1,
    pacienteDigitando: true,
    mensagens: [
      { id: 'm1', autor: 'paciente', texto: 'estou com dor no peito', horario: h(9, 18) },
      { id: 'm2', autor: 'bot', texto: 'Pelo que você descreveu, pode ser uma emergência médica. Ligue agora para o SAMU 192 ou vá ao pronto-socorro mais próximo.', horario: h(9, 18) },
    ],
  },
  {
    contactId: 'mock-0003',
    paciente: { nome: 'Javier Morales', pacienteId: '1004' },
    motivoContato: 'PREPARO_EXAME',
    emergencia: false,
    idioma: 'en_US',
    resumoIA: 'Patient asked in English about the preparation for a blood count test.',
    casoAberto: null,
    estado: 'ativa',
    naoLidas: 0,
    pacienteDigitando: false,
    mensagens: [
      { id: 'm1', autor: 'paciente', texto: 'In English, please.', horario: h(8, 51) },
      { id: 'm2', autor: 'bot', texto: "I'll help you in English. What is your Ares patient code?", horario: h(8, 51) },
      { id: 'm3', autor: 'paciente', texto: '1004. Do I need to fast before the blood count?', horario: h(8, 52) },
      { id: 'm4', autor: 'atendente', texto: 'Hi Javier! In most cases the blood count does not require fasting.', horario: h(8, 55), status: 'entregue' },
    ],
  },
  {
    contactId: 'mock-0004',
    paciente: { nome: 'Mariana Souza', pacienteId: '1002' },
    motivoContato: 'FINANCEIRO',
    emergencia: false,
    idioma: 'pt_BR',
    resumoIA: 'Pediu a segunda via do boleto do último exame.',
    casoAberto: null,
    estado: 'encerrada',
    naoLidas: 0,
    pacienteDigitando: false,
    tabulacao: 'Segunda via enviada',
    mensagens: [
      { id: 'm1', autor: 'paciente', texto: 'preciso da segunda via do boleto', horario: h(8, 30) },
      { id: 'm2', autor: 'atendente', texto: 'Pronto, Mariana! Enviei a segunda via no seu e-mail cadastrado.', horario: h(8, 34), status: 'lida' },
    ],
  },
]

export const respostasRapidasMock: RespostaRapida[] = [
  { atalho: 'saudacao', titulo: 'Saudação', texto: 'Olá, {{primeiroNome}}! Sou a Ana, da Ares Saúde. Como posso ajudar?' },
  { atalho: 'aguarde', titulo: 'Pedir um momento', texto: '{{primeiroNome}}, só um momento enquanto eu verifico para você.' },
  { atalho: 'jejum', titulo: 'Preparo de hemograma', texto: 'Na maioria dos casos, o hemograma não exige jejum. Confira se há orientação específica no seu pedido médico.' },
  { atalho: 'encerrar', titulo: 'Encerramento', texto: 'Posso ajudar em mais alguma coisa, {{primeiroNome}}? A Ares Saúde agradece o contato!' },
]

export const opcoesTabulacao = [
  'Agendamento realizado',
  'Agendamento remarcado',
  'Dúvida de preparo resolvida',
  'Segunda via enviada',
  'Emergência orientada',
  'Encaminhado para outra fila',
  'Outro',
]
