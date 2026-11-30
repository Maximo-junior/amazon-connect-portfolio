# ADR P10-04: Tabela única para CSAT e NPS

Status: aceito em 28/11/2026.

## Contexto

O Projeto 9 gravava a nota CSAT na tabela `AR_TB_Pesquisas_CSAT`, com `contact_id` como única chave. O Projeto 10 acrescentou o NPS no mesmo encerramento.

## Problema

Com só `contact_id` como chave, a segunda nota do mesmo atendimento sobrescreveria a primeira.

## Opções

Uma tabela por pesquisa resolveria, mas espalharia os dados e exigiria uma tabela nova a cada pesquisa futura, como o CES. Um único item por contato com dois campos (`csat`, `nps`) exigiria leitura antes da escrita ou updates parciais, e complicaria a validação de cada nota. Uma tabela única com chave composta `contact_id + tipo` guarda cada pesquisa como um item.

## Decisão

Tabela `AR_TB_Pesquisas`, on-demand, com partição `contact_id` e ordenação `tipo`. Uma Lambda única, `AR_LF_Pesquisa_Registrar`, recebe o tipo, valida a faixa de cada pesquisa e calcula a categoria do NPS.

## Justificativa

As notas do mesmo atendimento ficam juntas e podem ser lidas com uma Query por `contact_id`. Uma pesquisa nova entra como mais um valor de `tipo`, sem mudar a tabela. A Lambda continua com permissão mínima: só `PutItem` nessa tabela.

## Consequências

Relatórios por tipo de pesquisa e por período vão precisar de um índice secundário ou de exportação para análise. A tabela antiga e a Lambda antiga ficaram como caminho de volta e podem ser removidas. O texto livre do paciente nunca é gravado, só a nota.
