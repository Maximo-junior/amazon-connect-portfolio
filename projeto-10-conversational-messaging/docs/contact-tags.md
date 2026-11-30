# Contact tags

O flow de entrada marca cada contato com o bloco Contact tags ("Tags do contato"), logo depois do Set contact attributes que grava a classificação e antes da escolha da fila. Assim os valores já existem quando as tags são aplicadas, e também são marcados os contatos que não chegam a um agente, como os de fora do horário ou de fila cheia.

| Tag | Tipo | Valor |
|---|---|---|
| `Project` | fixa | `Ares` |
| `Env` | fixa | `dev` |
| `Motivo` | dinâmica | `$.Attributes.intencao` |
| `Urgencia` | dinâmica | `$.Attributes.urgencia` |
| `Emergencia` | dinâmica | `$.Attributes.emergencia` |

O Connect aceita até seis tags definidas pelo usuário por contato, e cria por conta própria a tag de sistema `aws:connect:instanceId`. Chave e valor aceitam letras, números, espaço e os símbolos `_ . : / = + @ -`. Os atributos usados são sensíveis a maiúsculas.

As saídas de sucesso e de erro do bloco seguem o atendimento: uma falha de marcação nunca trava o paciente.

## Atributo ou tag?

Atributo é dado de trabalho: o flow decide com ele e a agente o vê na ficha. Tag é etiqueta de gestão: serve para buscar contatos, filtrar relatórios, controlar acesso e separar custo. Os dois convivem no mesmo contato com papéis diferentes.

## Validação

No Contact search, um chat de teste mostrou `Env=dev`, `Motivo=FINANCEIRO`, `Project=Ares` e `Urgencia=BAIXA`. O caso de emergência mostrou `Emergencia=true`, `Urgencia=ALTA` e `Motivo=PRIORITARIO`, e a busca pelo filtro de tag `Emergencia: true` trouxe o contato.

Não encontrei cobrança própria para a marcação de contatos na página de preços do Connect.
