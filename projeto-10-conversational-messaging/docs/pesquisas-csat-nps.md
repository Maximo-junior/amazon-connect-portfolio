# Pesquisas CSAT e NPS

Quando a agente encerra o chat, o paciente recebe duas pesquisas em sequência:

| Pesquisa | Pergunta | Faixa | O que mede |
|---|---|---|---|
| CSAT | Como você avalia seu atendimento hoje na Ares Saúde? Responda com um número de 1 a 5. | 1 a 5 | Satisfação com aquele atendimento |
| NPS | Obrigado! E de 0 a 10, quanto você recomendaria a Ares Saúde a um amigo ou familiar? | 0 a 10 | Relação com a empresa como um todo |

Um paciente pode adorar a agente e mesmo assim estar insatisfeito com a clínica. Por isso as duas pesquisas medem coisas diferentes. No NPS, notas 9 e 10 são promotores, 7 e 8 neutros e 0 a 6 detratores; o índice é o percentual de promotores menos o de detratores, de -100 a +100. O CES, que mede o esforço do paciente, foi estudado e não implementado.

## Modelo de dados

```mermaid
erDiagram
    AR_TB_Pesquisas {
        string contact_id PK "chave de partição"
        string tipo SK "chave de ordenação: CSAT ou NPS"
        number nota
        boolean valida
        string categoria_nps "PROMOTOR, NEUTRO ou DETRATOR"
        string canal
        string paciente_id
        string fila
        string registrado_em
    }
```

A chave composta `contact_id + tipo` deixa a CSAT e a NPS do mesmo atendimento como itens separados e juntos na mesma partição. A tabela antiga, `AR_TB_Pesquisas_CSAT`, tinha só `contact_id` como chave e não comportaria as duas notas. A tabela usa o modo on-demand.

## Lambda AR_LF_Pesquisa_Registrar

Python 3.13, 128 MB, timeout de 3 segundos, variável de ambiente `TABLE_NAME=AR_TB_Pesquisas`. Ela recebe `tipo` e o texto da resposta, extrai o primeiro número, valida a faixa e grava o item. Respostas fora da faixa ou sem número ficam com `valida=false`. O texto livre do paciente não é gravado nem registrado em log, só a nota, por causa da LGPD.

A role `AR_ROLE_Lambda_Pesquisa` tem os logs básicos e uma política inline com apenas `dynamodb:PutItem` na tabela `AR_TB_Pesquisas`.

Retornos para o flow: `REGISTRADO`, `INVALIDO`, `ERRO` ou `TIPO_INVALIDO` em `status_pesquisa`.

## Frequência

No laboratório, as duas perguntas vêm sempre em sequência, para demonstrar as duas. Em produção, a recomendação seria CSAT em todo atendimento e NPS no máximo uma vez a cada 30 dias por paciente, porque o NPS mede a relação com a empresa, que não muda a cada conversa, e perguntar sempre cansa quem é atendido com frequência. Isso exigiria guardar a data da última resposta de cada paciente.

## Testes

| Caso | Esperado | Resultado |
|---|---|---|
| CSAT "5" | registrada, válida | 🟢 |
| NPS "nota 9" | registrada, PROMOTOR | 🟢 |
| NPS "ótimo" | inválida, sem número | 🟢 |
| tipo "XYZ" | recusado | 🟢 |
| Chat ponta a ponta: CSAT 5 e NPS 10 | dois itens no mesmo contact_id, NPS PROMOTOR | 🟢 |

Os itens de teste direto foram apagados depois.
