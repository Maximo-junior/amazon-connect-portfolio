# FinOps

O objetivo do laboratório é o menor custo possível, mas custo zero é algo a verificar no Billing, não a presumir. Os preços abaixo foram consultados nas páginas oficiais da AWS em novembro de 2026, região us-east-1, e podem mudar.

## O que gera cobrança neste projeto

| Recurso | Unidade de cobrança | O que gera custo | Observação |
|---|---|---|---|
| Amazon Connect, chat | por mensagem | cada mensagem enviada ou recebida | US$ 0,010 por mensagem. A página não diz se mensagens automáticas contam; assumi que contam. Por isso a posição na fila tem no máximo três atualizações. |
| AWS Lambda | requisições e GB-segundo | cada invocação | Free Tier de 1 milhão de requisições e 400 mil GB-s por mês. Volume de teste muito abaixo disso. |
| Amazon DynamoDB on-demand | leitura, escrita e armazenamento | cada GetItem e PutItem | US$ 0,625 por milhão de escritas, US$ 0,125 por milhão de leituras, 25 GB de armazenamento no Free Tier. |
| Amazon Lex V2 | por requisição de texto | cada mensagem tratada pelo bot | Volume de teste baixo. |
| Amazon Bedrock | por token | cada chamada ao modelo | Sem consumo: a quota da conta está em zero e todas as chamadas falharam antes de gerar tokens. |
| Métricas personalizadas de SLA | sem cobrança própria | — | A AWS informa que a personalização de níveis de serviço não tem custo adicional. |
| Contact tags | sem cobrança própria encontrada | — | Não encontrei linha de preço para a marcação. |
| CloudWatch Logs | ingestão e armazenamento | logs das Lambdas e flow logs | Definir retenção nos log groups para não acumular. |

## Decisões tomadas por custo

A posição na fila usa a métrica nativa do Connect em vez de Lambda, e as atualizações são limitadas a três. O NPS em produção seria perguntado no máximo uma vez a cada 30 dias por paciente, o que também reduz mensagens. As tabelas usam o modo on-demand, que não cobra capacidade parada.

## Custo real observado

| Período | Serviço | Valor | Fonte |
|---|---|---|---|
| `<preencher>` | Amazon Connect | `<preencher>` | Cost Explorer, filtro por serviço |
| `<preencher>` | Demais serviços | `<preencher>` | Cost Explorer |

Para preencher: Billing and Cost Management > Cost Explorer, período do projeto, agrupado por serviço. Se as cost allocation tags `Project` e `Env` estiverem ativadas, filtre por `Project=Ares`.

## Recursos para limpar depois

A Lambda `AR_LF_Registrar_CSAT` e a tabela `AR_TB_Pesquisas_CSAT` foram substituídas e ficaram como caminho de volta. Podem ser removidas quando o fluxo novo estiver estável. Os log groups das Lambdas devem ter retenção definida.
