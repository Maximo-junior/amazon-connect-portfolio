# Recursos configurados no Connect

Instância de laboratório em us-east-1, gerenciada pelo console nesta fase. Os nomes abaixo são os que estão no console hoje; a padronização para `AR_*` é uma pendência registrada.

## Filas

| Fila | Horário | Limite de contatos | SLA |
|---|---|---|---|
| Ares_Fila_Atendimento_Prioritario | Ares_Horario_Comercial | sem limite | 90% em 1 min |
| Ares_Fila_Agendamento | Ares_Horario_Comercial | sem limite | 80% em 3 min |
| Ares_Fila_Resultados_Exames | Ares_Horario_Comercial | sem limite | 80% em 5 min |
| Ares_Fila_Financeiro_Convenios | Ares_Horario_Comercial | 10 | 80% em 5 min |

Routing profile da agente: `Ares_Perfil_Recepcao_Digital`.

## Horários

| Horário | Funcionamento | Exceções |
|---|---|---|
| Ares_Horario_Comercial | segunda a sexta, 7h às 19h, America/Sao_Paulo | herda os feriados do AR_HO_Feriados_Nacionais (modo Inherit) |
| AR_HO_Feriados_Nacionais | horário semanal padrão da tela, sem efeito nos filhos | Feriado_Natal (25/12) e Feriado_AnoNovo (01/01), anuais, Closed, de 27/11/2026 a 31/12/2030 |

Decisão em [ADR P10-01](../../docs/adr/ADR-P10-01-feriados-por-heranca.md).

## Métricas e painel

Métricas personalizadas `AR_SL_Prioritario_1min`, `AR_SL_Agendamento_3min`, `AR_SL_Resultados_5min` e `AR_SL_Financeiro_5min`, e o dashboard `AR_DASH_SLA_Chat`. Detalhes em [docs/sla.md](../../docs/sla.md).

## Respostas rápidas

Respostas prontas para a agente, buscadas pelo atalho no chat: preparo de exame, encerramento e saudação, entre outras. A agente usa; quem edita é o perfil de supervisor. Os nomes ainda não seguem o padrão `AR_QR_<Assunto>_<Nome>`.

## View da agente

`AR_VW_Ficha_Paciente`, exibida pelo flow `AR_FL_Guia_Atendente`, com identificação do paciente, contexto da triagem, resumo e protocolo de atendimento.

## Bot e Lambdas ligadas à instância

Bot Lex V2 `AR_BOT_Recepcao` e as Lambdas `AR_LF_Paciente_Identificar`, `AR_LF_Recepcao_Classificar` e `AR_LF_Pesquisa_Registrar`, associadas à instância para poderem ser chamadas pelos flows.
