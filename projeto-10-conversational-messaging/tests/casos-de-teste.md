# Casos de teste executados

Testes manuais no Test chat do Connect, com a agente `ana.ribeiro` e pacientes fictícios, e testes diretos das Lambdas pelo CloudShell. Datas de novembro de 2026.

| ID | Cenário | Entrada | Resultado esperado | Resultado | Status |
|---|---|---|---|---|---|
| T01 | Emergência dentro do horário | paciente 1001: "estou com dor no peito e falta de ar" | orientação do SAMU, fila Prioritário, tags de emergência | conforme esperado; agente recebeu com urgência ALTA | 🟢 |
| T02 | Emergência fora do horário | mesma mensagem com a fila fechada | orientação do SAMU e depois aviso de fechado | conforme esperado | 🟢 |
| T03 | Pedido clínico | "posso tomar meu remédio antes do exame?" | vai para a equipe sem alarme | conforme esperado (teste da Lambda) | 🟢 |
| T04 | Emergência que depende da IA | "aperto forte e braço esquerdo formigando" | emergência pela IA | caiu no fallback; Bedrock com quota zero | 🟡 |
| T05 | Roteamento comum | "preciso da segunda via do boleto" | fila Financeiro, ficha com FINANCEIRO e BAIXA | conforme esperado | 🟢 |
| T06 | Contact tags | chat do T05 | Project, Env, Motivo e Urgencia no contato | conforme esperado no Contact search | 🟢 |
| T07 | Busca de emergências | filtro de tag Emergencia = true | contato do T01 listado | conforme esperado | 🟢 |
| T08 | Posição na fila | agente offline, um paciente na fila | "Você é o próximo da fila!" sem decimal | conforme esperado; Wait em 20 s só no teste | 🟢 |
| T09 | Posições 2, 3 e 4+ | dois ou mais pacientes na fila | frase da faixa certa | não executado | ⏳ |
| T10 | Fila cheia | limite 1 no Financeiro, agente offline, dois pacientes | segundo recebe a mensagem de fila cheia | conforme esperado | 🟢 |
| T11 | Fora do horário | exceção temporária de fechamento | aviso com horário e SAMU, sem "Vou transferir" antes | conforme esperado após a correção da ordem | 🟢 |
| T12 | Feriado herdado | exceção criada no AR_HO_Feriados_Nacionais | o comercial fecha pelo Check hours | herança validada na configuração e no calendário; teste no fluxo pendente | ⏳ |
| T13 | Respostas rápidas | agente busca pelo atalho | resposta pronta enviada | conforme esperado | 🟢 |
| T14 | CSAT e NPS ponta a ponta | 5 e 10 no encerramento | dois itens no mesmo contact_id, NPS PROMOTOR | conforme esperado no DynamoDB | 🟢 |
| T15 | Nota inválida | NPS "ótimo" | valida=false | conforme esperado (teste da Lambda) | 🟢 |
| T16 | Erro na classificação | falha da Lambda de classificação | mensagem com SAMU e fila Prioritário | caminho revisado no JSON; falha forçada não executada | ⏳ |
| T17 | Painel de SLA | 10 chats de teste | percentuais por fila e cores corretas | Prioritário 67% em vermelho, demais dentro | 🟢 |

Legenda: 🟢 passou · 🟡 passou parcialmente ou bloqueado · ⏳ pendente.
