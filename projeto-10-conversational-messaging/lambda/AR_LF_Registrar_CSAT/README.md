# AR_LF_Registrar_CSAT (legado)

Lambda do Projeto 9 que gravava só a nota CSAT na tabela `AR_TB_Pesquisas_CSAT`, com `contact_id` como única chave.

Foi substituída no Projeto 10 pela [AR_LF_Pesquisa_Registrar](../AR_LF_Pesquisa_Registrar/README.md) e pela tabela `AR_TB_Pesquisas`, que guardam CSAT e NPS do mesmo atendimento como itens separados. O motivo está no [ADR P10-04](../../docs/adr/ADR-P10-04-tabela-unica-de-pesquisas.md).

A função e a tabela antiga continuam na conta como caminho de volta e podem ser removidas quando o fluxo novo estiver estável.
