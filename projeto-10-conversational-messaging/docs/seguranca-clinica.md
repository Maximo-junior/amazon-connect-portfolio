# Segurança clínica

Num chatbot de saúde, o maior risco não é o bot errar a fila: é um paciente em emergência ficar esperando no chat. Por isso, se a mensagem tem sinais de emergência, o paciente recebe na hora a orientação de ligar para o SAMU 192 ou ir ao pronto-socorro, com o aviso para não esperar o atendimento por ali, e depois é encaminhado para a fila Prioritário com urgência ALTA, para alguém da equipe conferir o caso.

## As camadas de detecção

A Lambda `AR_LF_Recepcao_Classificar` aplica as regras nesta ordem. Saúde mental e emergência marcam `emergencia=true`; o pedido clínico não, porque não é alarme, só um assunto que o bot não deve responder sozinho.

```mermaid
flowchart TD
    A[Mensagem do paciente] --> N[Normaliza: minúsculas, sem acento, espaços únicos]
    N --> R1{Lista de saúde mental?}
    R1 -->|sim| SM[SAÚDE MENTAL<br/>SAMU 192 e CVV 188 · fila Prioritário · urgência ALTA<br/>origem_alerta = LISTA_SAUDE_MENTAL]
    R1 -->|não| R2{Lista de emergência?}
    R2 -->|sim| E[EMERGÊNCIA<br/>SAMU 192 · fila Prioritário · urgência ALTA<br/>origem_alerta = LISTA_EMERGENCIA]
    R2 -->|não| R3{Pedido clínico?}
    R3 -->|sim| PC[PEDIDO CLÍNICO<br/>fila Prioritário · urgência MÉDIA · sem alarme]
    R3 -->|não| IA{Bedrock + Guardrail}
    IA -->|emergencia = true| E2[EMERGÊNCIA<br/>origem_alerta = IA]
    IA -->|ok| C[Motivo, urgência e resumo pela IA]
    IA -->|erro ou throttling| FB[Fallback por palavras-chave]
```

A lista roda antes de qualquer IA porque a regra crítica não pode depender de um modelo estar no ar ou acertar. Como o texto é normalizado, erros comuns também são pegos: "dor no peto", "desmaiou", "convulsão" (os termos são trechos como `desmai` e `convuls`).

Separar os três casos corrigiu um problema da versão anterior, que misturava emergência com pedido de remédio e mandava alerta do SAMU para perguntas comuns. Alarme falso demais faz as pessoas ignorarem o alarme verdadeiro.

Transferir depois da orientação, em vez de encerrar o chat, protege contra falsos positivos, como "tive dor no peito semana passada e quero marcar um cardiologista": um humano confere. Fora do horário, o paciente recebe a orientação e depois o aviso de atendimento fechado.

## Registro do caso

Toda emergência fica registrada no contato:

| Onde | Campo | Valor |
|---|---|---|
| Contact tag | `Emergencia` | `true` |
| Contact tag | `Urgencia` | `ALTA` |
| Contact tag | `Motivo` | `PRIORITARIO` |
| Atributo | `emergencia` | `true` |
| Atributo | `origem_alerta` | `LISTA_EMERGENCIA`, `LISTA_SAUDE_MENTAL`, `IA` ou `ERRO_CLASSIFICACAO` |
| Atributo | `resumo_ia` | Alerta de segurança: possível emergência médica. Orientado a ligar para o SAMU 192. |

No Contact search, o filtro de tag `Emergencia = true` traz todos os casos para auditoria.

## Privacidade

O log da Lambda registra só a regra acionada e a origem do alerta, nunca o texto do paciente. O prompt pede ao modelo que não faça diagnóstico nem indique medicamento, e o Guardrail `AR_GR_Clinico` bloqueia essas respostas e PII.

## A IA está bloqueada

Os logs mostraram `ThrottlingException` em todas as chamadas ao Bedrock. No Service Quotas, a quota aplicada é 0 tokens por minuto para o Nova Micro e para os demais modelos, um problema conhecido de contas novas. A correção depende de um caso no Suporte da AWS, que ainda não foi aberto.

Consequência: a segunda camada (IA) está implementada no código, mas não roda. Mensagens que dependeriam dela, como "aperto forte e braço esquerdo formigando", caem no fallback. A primeira camada (lista) protege os casos mais comuns, e o roteamento funciona normalmente pelo fallback.

## Testes

| Mensagem | Resultado esperado | Resultado |
|---|---|---|
| estou com dor no peito e falta de ar | Emergência pela lista | 🟢 SAMU, fila Prioritário, tags registradas |
| minha mãe desmaiou | Emergência pela lista | 🟢 |
| posso tomar meu remédio antes do exame? | Pedido clínico, sem alarme | 🟢 |
| segunda via do boleto | Financeiro | 🟢 |
| aperto forte e braço esquerdo formigando | Emergência pela IA | 🟡 caiu no fallback, IA bloqueada |
| emergência fora do horário | Orientação e depois aviso de fechado | 🟢 |

Classificação: regra determinística 🟢 · desvio de emergência no flow 🟢 · registro por tags e atributos 🟢 · regra da IA 🟡 bloqueada pela quota.
