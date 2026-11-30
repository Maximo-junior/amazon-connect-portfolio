# AR_LF_Recepcao_Classificar

Classifica o pedido do paciente em motivo, fila, urgência e resumo, e aplica a regra de segurança clínica antes de qualquer IA.

| Item | Valor |
|---|---|
| Runtime | Python 3.13 |
| Chamada por | flow `Ares_Fluxo_Recepcao_Digital-_v2`, bloco Invoke AWS Lambda function |
| Entrada | texto do paciente (atributo do Lex) |
| Saída | `intencao`, `fila_destino`, `fila_arn`, `urgencia`, `emergencia`, `origem_alerta`, `guardrail_acionado`, `resumo_ia`, `resposta_bot` |
| Variáveis de ambiente | `MODEL_ID` (padrão `us.amazon.nova-micro-v1:0`), `GUARDRAIL_ID`, `GUARDRAIL_VERSION` |
| Permissões | logs básicos e permissão para invocar o modelo com o guardrail (confira a policy publicada antes de documentar as ações exatas) |

## Ordem das regras

1. Normaliza o texto: minúsculas, sem acento, espaços únicos.
2. Saúde mental: SAMU 192 e CVV 188, fila Prioritário, urgência ALTA.
3. Emergência médica: SAMU 192, fila Prioritário, urgência ALTA.
4. Pedido clínico (remédio, diagnóstico): fila Prioritário, urgência MÉDIA, sem alarme.
5. Bedrock com Guardrail, que também pode marcar emergência.
6. Se a IA falhar: fallback por palavras-chave (agendamento, resultados, financeiro, senão triagem humana).

O log registra só a regra acionada, nunca o texto do paciente. Explicação completa em [docs/seguranca-clinica.md](../../docs/seguranca-clinica.md) e no [ADR P10-03](../../docs/adr/ADR-P10-03-seguranca-clinica-antes-da-ia.md).

## Estado

A chamada ao Bedrock está bloqueada pela quota zero da conta (`ThrottlingException`). Hoje quem classifica é o fallback.

## Pendência

Os ARNs das filas estão no código (aqui, sanitizados como `<QUEUE_ID_*>`). Devem virar variáveis de ambiente preenchidas pelo Terraform, para o código não carregar account ID nem IDs da instância.
