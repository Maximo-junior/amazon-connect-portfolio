# ADR-P11-03: atendimento multilíngue com registro de idiomas

**Status:** aceito em 03/12/2026 (regra de troca de idioma confirmada em 03/12/2026); nota de execução em 07/12/2026 no fim do documento
**Data:** 03/12/2026
**Projeto:** P11 (Ares AI Nativa)
**Decisores:** Máximo (dono do portfólio), com revisão técnica do mentor

## Contexto

O P11 coloca um agente de IA nativo do Amazon Connect na recepção do chat e do WhatsApp da Ares. A Ares atende pacientes que não falam português. O Javier Morales (1004) é hispanofalante, e a demonstração do P11 vai incluir um paciente anglófono fictício (1005, Boris Turner). O agente precisa responder em português e em inglês, e a arquitetura precisa aceitar outros idiomas no futuro sem retrabalho.

A regra de negócio é simples: **o idioma da resposta é o idioma em que o paciente escreve, independentemente de quem ele é.** Um paciente brasileiro que escreve em inglês é atendido em inglês. O cadastro do paciente não guarda nem decide o idioma.

A documentação atual mostra três limites da plataforma:

1. O AI agent de orquestração tem um único campo `locale`. Ele define um idioma por agente, não uma lista.
2. Para autoatendimento, o idioma padrão é o inglês. Outros idiomas exigem customizar os prompts.
3. Os prompts aceitam variáveis vindas da sessão no formato `{{$.Custom.<chave>}}`. A forma prevista de gravar esses dados é o flow chamar a API `UpdateSessionData`.

Há ainda uma restrição própria da Ares: mensagens de emergência e textos de preparo de exames são conteúdo aprovado. O agente repassa esses textos sem reescrever. Uma tradução feita pela IA quebraria essa regra.

## Problema

Como fazer um agente com um único `locale` atender em mais de um idioma, sem que a IA invente traduções de conteúdo clínico, e de um jeito que acrescentar um idioma novo exija mexer num único lugar?

## Requisitos da decisão

1. Responder em pt-BR e en-US desde já.
2. Acrescentar um idioma novo mexendo num único lugar, com o mínimo de configuração.
3. Nenhum texto clínico ou de segurança traduzido pela IA.
4. Detectar emergência em qualquer idioma cadastrado, mesmo quando o paciente troca de idioma no meio da conversa.
5. Custo dentro do teto de US$ 10 do P11.

## Opções consideradas

### A. Só o prompt

Um agente, com um prompt que diz "responda no idioma em que o paciente escrever".

- **Prós:** é o mais simples, sem Lambda nova nem detecção.
- **Contras:** a IA decide o idioma a cada mensagem e pode alternar no meio da conversa. Não existe um atributo de idioma para o restante do sistema. Os textos aprovados existiriam só em português, e a IA teria de traduzi-los, o que fere o requisito 3.
- **Descartada** pelos requisitos 3 e 4 e pela falta de controle.

### B. Um agente por idioma

O flow detecta o idioma e escolhe entre um agente pt-BR e outro en-US, cada um com o seu `locale` e o seu prompt.

- **Prós:** o comportamento de cada idioma fica isolado.
- **Contras:** cada idioma novo exige criar e configurar outro agente e outro prompt no console. As instruções se duplicam e tendem a divergir.
- **Descartada** pelo requisito 2.

### C. Híbrida: detecção determinística, um agente e registro de idiomas (escolhida)

1. **Um registro de idiomas:** uma pasta `config/idiomas/` com um arquivo JSON por idioma. Cada arquivo traz o código que o detector devolve, as mensagens fixas, as listas de sinais de alerta e os textos de preparo aprovados, com versão.
2. **O Terraform lê a pasta com `fileset`** e gera a Lambda layer `AR_LAYER_Idiomas`, os textos de preparo de cada idioma na `AR_TB_PreparoExames` e a lista de idiomas aceitos, que a detecção lê da própria layer.
3. **Detecção determinística no início da conversa:** o flow chama a `AR_LF_Idioma_Detectar` até obter `DETECTADO` ou até a terceira mensagem. Ela usa o Amazon Comprehend e só aceita idiomas presentes no registro. O resultado vai para o atributo do contato `idioma` e para a sessão da IA (`UpdateSessionData`, chave `idioma`). Depois disso, o idioma fica fixo (ver "Regras de detecção").
4. **Um único agente e um único prompt**, que manda responder sempre no idioma `{{$.Custom.idioma}}`.
5. **Textos sensíveis fora da IA:** as Lambdas devolvem as mensagens de emergência e os textos de preparo já no idioma do contato, lidos do registro.

## Decisão

Adotar a **opção C**.

## Justificativa

- **Atende ao requisito 2.** Um idioma novo é um arquivo novo e um `terraform apply`.
- **A decisão do idioma é tomada por regra, não pela IA.** Isso dá um atributo `idioma` confiável para o histórico, para o atendente humano e para as métricas.
- **O conteúdo clínico continua aprovado em cada idioma.** Sem texto aprovado num idioma, a ferramenta responde `NAO_ENCONTRADO`, e o agente oferece um atendente em vez de traduzir.
- **Segue o caminho previsto pela própria AWS**, que é customizar o prompt com variáveis da sessão.

## Regras de detecção

1. Aceitar o idioma detectado só com confiança de 0,80 ou mais, a ser calibrada nos testes.
2. Texto com menos de 20 caracteres não vai ao Comprehend (a API exige no mínimo 20). Com texto curto ou confiança baixa, manter o padrão pt_BR e tentar de novo na mensagem seguinte, até a terceira.
3. Idioma detectado que não está no registro: usar pt_BR e registrar `idioma_nao_suportado` no log, sem o texto.
4. **Depois de `DETECTADO`, o idioma fica fixo até o fim da conversa.** A detecção não roda de novo a cada mensagem.
5. Pedido explícito de troca ("english, please", "pode ser em português") troca o idioma na hora. Essa parte fica a cargo de uma instrução no prompt, que aciona a mesma gravação na sessão.

### Alternativa avaliada e rejeitada em 03/12/2026: detectar em toda mensagem

Foi avaliado detectar o idioma em toda mensagem longa e trocar quando a confiança passasse de 0,80. A alternativa foi rejeitada pelo Máximo: é comum o paciente brasileiro usar termos em inglês no meio da conversa ("check-up", "fast", "delivery", nome de exame ou de convênio), e uma troca automática de idioma por causa disso confunde o paciente. Uma troca de idioma que o paciente não pediu é pior do que continuar no idioma em que a conversa começou. A troca deliberada continua possível pela regra 5, quando o paciente pede. Como efeito colateral, o custo fica limitado a no máximo três chamadas ao Comprehend por conversa.

## Segurança clínica

- **A verificação de emergência roda as listas de todos os idiomas cadastrados em toda mensagem**, não só a do idioma detectado. Um paciente pode começar em inglês e escrever em português num momento de susto. Só a mensagem de orientação sai no idioma do contato. Essa regra é independente da regra 4 de detecção: o idioma da conversa fica fixo, mas a vigilância de emergência nunca fica.
- **As listas de sinais de alerta de cada idioma são escritas e revisadas por uma pessoa.** Esse é o único passo de um idioma novo que não pode ser automático.
- O número do SAMU (192) e o do CVV (188) continuam os mesmos em qualquer idioma, porque o atendimento é no Brasil. A mensagem em inglês explica o que é cada serviço.

## Consequências

**Positivas**
- Um idioma novo exige um arquivo, e nada de console.
- As Lambdas deixam de ter texto fixo no código, e a revisão de conteúdo passa a ser um diff num JSON.
- O atributo `idioma` fica disponível para o roteamento por proficiência no P19 e para o dashboard no P16.

**Negativas e limites aceitos**
- Uma Lambda a mais na entrada do chat, com no máximo três chamadas ao Comprehend por conversa.
- O fallback do Lex do P10 só tem pt-BR. Num idioma sem locale no Lex, o fallback encaminha direto para um humano, com a mensagem do registro daquele idioma.
- Os atendentes humanos da Ares, no laboratório, só atendem em português. O roteamento por idioma fica para o P19.
- O `locale` do agente fica em pt_BR e pode influenciar partes que não controlamos. A mitigação é testar os 30 casos também em inglês e medir.
- Um paciente que troca de idioma sem pedir continua sendo atendido no idioma inicial (regra 4). Aceito de propósito.

## Custo

- **Comprehend:** cobrado em unidades de 100 caracteres, com mínimo de 3 unidades por requisição. Há free tier de 50 mil unidades por mês por 12 meses a partir da primeira requisição, mas a elegibilidade da conta ainda não foi verificada. São no máximo três chamadas por conversa.
- **Lambda e layer:** desprezível.

## Impacto no que já foi construído

| Recurso | Mudança |
|---|---|
| `AR_LF_Emergencia_Verificar` | lê listas e mensagens da layer; checa todos os idiomas; devolve a mensagem no idioma do contato (M2) |
| `AR_LF_Preparo_Consultar` | lê o `idioma` do atributo do contato e devolve o texto aprovado daquele idioma; sem tradução aprovada, devolve `NAO_ENCONTRADO` (M3) |
| `AR_TB_PreparoExames` | itens com um texto por idioma, gerados a partir do registro (M3) |
| `AR_LF_Idioma_Detectar` | nova (M4) |
| `AR_LAYER_Idiomas` | nova (M1) |
| Contratos das ferramentas | o `idioma` entra como atributo do contato, lido pelas Lambdas, e não como parâmetro digitado pelo agente |
| Paciente de teste | novo paciente fictício anglófono: 1005, Boris Turner |

## Como acrescentar um idioma (procedimento final)

1. Criar `config/idiomas/<codigo>.json`, por exemplo `es_ES.json`, copiando a estrutura de um existente.
2. Preencher as mensagens e os textos de preparo **revisados por uma pessoa**.
3. Escrever as listas de sinais de alerta do idioma **revisadas por uma pessoa** e acrescentar casos de teste de emergência naquele idioma.
4. Rodar os testes (`pytest`) e o `terraform plan`; o plan deve mostrar só a nova versão da layer, as Lambdas que a usam e os itens de preparo atualizados.
5. `terraform apply`.
6. Opcional: acrescentar o locale ao bot Lex do fallback.

## Testes de aceitação

1. Paciente escreve em inglês com frase longa: o atributo `idioma` vira `en_US`, e o agente responde em inglês.
2. **Paciente brasileiro (Mariana, 1002) escreve em inglês: é atendido em inglês** (o idioma não vem do cadastro).
3. Paciente escreve "hi": o idioma fica em pt_BR na primeira mensagem e é corrigido na segunda.
4. **Paciente que começou em português usa um termo em inglês no meio ("preciso de um check-up"): a conversa continua em português.**
5. Paciente pede "english, please": a conversa passa para inglês.
6. Emergência em inglês ("chest pain, can't breathe"): a categoria é `EMERGENCIA_MEDICA`, com a mensagem em inglês.
7. Paciente começa em inglês e escreve "dor no peito": a emergência é detectada, mesmo com o idioma do contato em inglês.
8. Preparo em inglês para um exame sem tradução aprovada: a ferramenta devolve `NAO_ENCONTRADO`, e o agente oferece um atendente.
9. Mensagem em um idioma fora do registro: o idioma cai para pt_BR, e o log registra `idioma_nao_suportado`.
10. Os 30 casos do plano de testes rodam também em inglês.

## Nota de execução (07/12/2026)

Na construção, a Recepcionista foi feita no agentic CX designer, e não como AI agent de orquestração; por isso o idioma não chega por `UpdateSessionData` e `{{$.Custom.idioma}}`. O fluxo do Connect detecta o idioma pela mensagem inicial com o `AR_MOD_DetectarIdioma`, a Recepcionista chama o mesmo módulo como ferramenta até a terceira mensagem, e o valor chega ao prompt como context variable `idioma` do bloco Agentic CX. O registro de idiomas, a layer, as Lambdas e a regra de emergência em todos os idiomas ficaram como decidido aqui. Os textos fixos da aplicação passaram a usar o recurso Translations, escolhidos pelo Language do contato, que o fluxo define a partir do `idioma` (ADR-P11-04). O agente de apoio da atendente usa `locale` pt_BR, como previsto.

## Confidencialidade

Esta solução foi desenhada do zero a partir da documentação pública da AWS. Ela não usa prompts, arquitetura, nomes nem material de nenhum empregador ou cliente. No portfólio, é apresentada como projeto pessoal.

## Fontes

- Idioma do AI agent e campo `locale`: https://docs.aws.amazon.com/connect/latest/adminguide/configure-language-support-for-q-in-connect.html
- Configuração do agente de orquestração (`locale`): https://docs.aws.amazon.com/connect/latest/APIReference/API_amazon-q-connect_OrchestrationAIAgentConfiguration.html
- Idiomas suportados e customização de prompts para autoatendimento: https://docs.aws.amazon.com/connect/latest/adminguide/supported-languages.html
- Dados customizados na sessão e variáveis `{{$.Custom.<chave>}}`: https://docs.aws.amazon.com/connect/latest/adminguide/custom-data-q.html
- Detecção de idioma (mínimo de 20 caracteres): https://docs.aws.amazon.com/comprehend/latest/APIReference/API_DetectDominantLanguage.html
- Preço e free tier do Comprehend: https://aws.amazon.com/comprehend/pricing/
