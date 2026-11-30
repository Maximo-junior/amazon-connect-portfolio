# AR_LF_Pesquisa_Registrar

Grava as notas de CSAT e NPS na tabela `AR_TB_Pesquisas`.

| Item | Valor |
|---|---|
| Runtime | Python 3.13 |
| Memória e timeout | 128 MB, 3 segundos |
| Chamada por | flow `AR_CF_Disconnect_Pesquisa_CSAT_NPS`, duas vezes (CSAT e NPS) |
| Parâmetros do flow | `tipo` (`CSAT` ou `NPS`) e `nota` (texto digitado pelo paciente) |
| Variável de ambiente | `TABLE_NAME=AR_TB_Pesquisas` |
| Role | `AR_ROLE_Lambda_Pesquisa`: logs básicos e `dynamodb:PutItem` só na tabela `AR_TB_Pesquisas` |
| Retorno | `status_pesquisa`: `REGISTRADO`, `INVALIDO`, `ERRO` ou `TIPO_INVALIDO` |

## Regras

Extrai o primeiro número do texto. Faixas: CSAT de 1 a 5, NPS de 0 a 10. Fora da faixa ou sem número, grava `valida=false`. No NPS, calcula `categoria_nps`: PROMOTOR (9 e 10), NEUTRO (7 e 8) ou DETRATOR (0 a 6). Grava também `canal`, `paciente_id`, `fila` e `registrado_em`. O texto livre não é gravado nem logado.

Modelo de dados e testes em [docs/pesquisas-csat-nps.md](../../docs/pesquisas-csat-nps.md).

## Código

Coloque aqui o `lambda_function.py` exatamente como está publicado. Ele está no CloudShell em `~/ares-pesquisa/lambda_function.py`, ou no console da Lambda em Code > Download. Antes do commit, rode `bash scripts/verificar_segredos.sh`.
