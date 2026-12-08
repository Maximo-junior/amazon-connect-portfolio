# ADR-P11-04: texto fixo determinístico, idioma da sessão e mensagem inicial

Status: aceito
Data: 07/12/2026
Projeto: P11 (Ares AI Nativa)

## Contexto

A Recepcionista (AR_ACX_Recepcao, no agentic CX designer) atende em português e em inglês. Até a v0.1.8, a saudação era gerada pelo modelo, e a pesquisa, as transferências e o fallback eram textos fixos só em português. Dois experimentos mostraram o problema. Na v0.1.7, a saudação saía sempre em português, mesmo com o idioma do contato em inglês. Na v0.1.8, colocamos no prompt exemplos de saudação por idioma, e o paciente sem idioma definido passou a ser cumprimentado em inglês: o modelo copiou o exemplo em vez de seguir a regra (achado 76).

Além disso, quando o paciente abre o chat já com uma pergunta (a mensagem inicial, `$.Media.InitialMessage`), essa pergunta não chega à aplicação como fala do paciente. Ele recebe a saudação e precisa escrever o pedido de novo (achado 80).

## Problema

Como garantir que os textos que a Ares controla saiam sempre no idioma certo, sem depender de o modelo seguir regras de idioma, e o que fazer com a mensagem inicial sem abrir uma brecha na segurança clínica?

## Opções avaliadas

**A. Deixar tudo com o modelo**, com regras e exemplos no prompt. É o mais simples de configurar, mas a v0.1.8 mostrou que o modelo erra o idioma justamente onde não pode errar, na primeira frase do atendimento.

**B. Texto fixo traduzido pelo recurso Translations do designer, escolhido pelo idioma da sessão.** A saudação vira um nó Basic com texto fixo, e as traduções são mantidas num CSV (Download → preencher → Upload → Apply). O idioma da sessão é o Language do contato, que o fluxo do Connect define antes do bloco Agentic CX a partir do atributo `idioma`. O modelo continua livre só no que é texto livre.

**C. Um fluxo por idioma na aplicação.** Resolve o idioma, mas duplica fluxos e prompts e vai contra o registro único de idiomas do ADR-P11-03.

Para a mensagem inicial, foram testadas duas variantes de passar o texto à Recepcionista como context variable (`mensagemInicial`), com um Split que pulava a saudação fixa. Na v0.1.11, com ferramenta na primeira rodada, a aplicação caiu no ARFLFallback. Na v0.1.12, sem ferramenta na primeira rodada, a IA ignorou a mensagem e respondeu de forma genérica, no masculino ("Bem-vindo").

## Decisão

Opção B para os textos: tudo que a Ares controla é texto fixo traduzido; a IA só escreve o que é conversa livre. O fluxo do Connect mapeia `idioma = en_US` para Language en-US e qualquer outro valor para pt-BR (es_ES cai em pt-BR até existir tradução).

Para a mensagem inicial: ela passa pela regra de emergência no fluxo do Connect, antes da IA, com o `AR_MOD_VerificarEmergencia`. Responder a ela pela IA foi descartado; o achado 80 fica como limitação documentada.

## Justificativa

Texto fixo é verificável: o mesmo CSV que está no repositório é o que o paciente vê, e uma revisão de conteúdo vira um diff. A regra de idioma deixa de depender de o modelo obedecer ao prompt.

A checagem da mensagem inicial no fluxo fecha uma brecha que a passagem por context variable teria aberto: o texto passado assim não passa pelo guardrail de entrada nem pelo ARFLSeguranca, que só olham mensagens digitadas. Com a checagem antes da IA, uma emergência na primeira mensagem é tratada de forma determinística, mesmo sem a IA responder a ela.

## Consequências

Toda frase fixa nova precisa de tradução antes do deploy, e as traduções só valem depois do deploy com o idioma em Deployment languages. No chat web sem mensagem inicial, o idioma só é descoberto depois da saudação, então a saudação e os textos fixos ficam em português até lá; a IA responde no idioma do paciente desde a primeira resposta. Com mensagem inicial, o paciente recebe a saudação fixa e precisa repetir o pedido.

## O que mudaria esta decisão

Se o bloco Agentic CX passar a entregar a mensagem inicial como primeira fala do paciente, ou se a causa da falha da v0.1.11 for identificada nos logs, a resposta à mensagem inicial pode voltar, mantendo a checagem de emergência antes da IA. A comparação com o SelfServiceOrchestrator do AI agent designer, no Projeto 18, também deve testar esse ponto.

## Evidências

Builds v0.1.7 a v0.1.12 no histórico de deploy da aplicação; commits 5765b52 (saudação fixa e idioma da sessão) e d58de5c (checagem da mensagem inicial); testes registrados em `P11_STATUS_PASSO13.md` (linhas 13.8 a 13.15) e `P11_RETOMADA_ACHADO80.md`.
