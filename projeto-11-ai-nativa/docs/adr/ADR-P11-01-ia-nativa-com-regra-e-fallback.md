# ADR-P11-01 — IA nativa do Connect com regra determinística e fallback

Status: aceito; revisado em 07/12/2026 (fallback e verificações, ver a seção final)
Data: 01/12/2026

## Contexto

Nos Projetos 9 e 10, o chat da Ares funciona com o Lex, que recebe a mensagem, e com a Lambda AR_LF_Recepcao_Classificar. Essa Lambda aplica primeiro a regra de emergência e depois tenta classificar o motivo com o Bedrock. Como a quota do Bedrock está zerada na conta, toda classificação cai no fallback por palavras-chave. Esse caminho funciona e tem evidência gravada em vídeo.

A instância ares-saude-v2 está no plano Connect Customer. Nesse plano, o autoatendimento por IA e a assistência em tempo real estão incluídos no preço por mensagem de chat. A P11-A0 confirmou que o agentic CX designer e o AI agent designer estão disponíveis na instância.

## Problema

Precisamos definir quem conversa com o paciente e quem apoia a atendente no P11, sem perder a segurança clínica nem a disponibilidade que já existem.

## Opções avaliadas

**A. Manter o Lex + Lambda + Bedrock.** É o caminho conhecido e já validado. Só que a parte de IA continua bloqueada pela quota, o Bedrock seria cobrado por token à parte e o portfólio não mostraria os recursos atuais do Connect.

**B. Substituir tudo pela IA nativa.** Tem a melhor experiência e o custo já está incluído no plano. Por outro lado, a segurança clínica passaria a depender de um modelo interpretar corretamente a mensagem, e não haveria plano B validado se a IA falhasse.

**C. IA nativa com regra determinística antes e fallback depois.** O agentic CX designer atende o paciente e o AI agent designer apoia a atendente. A regra de emergência continua num bloco de Lambda no flow, executado antes de qualquer IA. A saída de erro do bloco Agentic CX leva ao caminho do P10. A desvantagem é manter dois caminhos de autoatendimento e testar os dois.

## Decisão

Opção C.

## Justificativa

A segurança clínica não pode ser probabilística. A detecção de emergência continua sendo uma regra com lista fixa de sinais de alerta, executada antes da IA. Se ela falhar, o flow segue o caminho seguro: mostra o SAMU 192 e encaminha para a AR_Q_Prioritario. A IA vira uma camada a mais, não a única.

As duas IAs falham de forma independente. Se a IA do paciente falhar, a saída Error do bloco Agentic CX cai no Lex do P10. Se a IA da atendente falhar, ela só perde as sugestões e continua atendendo, porque aí o plano B é o humano.

As ferramentas do agente são flow modules publicados, chamados pelo recurso de data request do tipo "Connect flow module". Assim, as Lambdas e o DynamoDB continuam como fonte da verdade, e a IA decide quando consultar, mas não inventa o dado. Esse caminho dispensa o AgentCore Gateway no P11, o que elimina uma cobrança à parte e um ponto de falha.

Quanto ao custo, o plano Connect Customer já inclui o autoatendimento e a assistência em tempo real no preço da mensagem. O Bedrock chamado direto pela Lambda deixa de ser usado no P11.

## Consequências

Algumas mudanças valem a partir deste ADR:

- A AR_LF_Recepcao_Classificar sai do caminho principal e fica só no fallback.
- Os flow modules das ferramentas precisam ser publicados e habilitados para invocação externa.
- Todo nó de data request precisa de tratamento na saída de falha.
- A ferramenta que grava dados precisa ser idempotente, porque um turno repetido pode chamá-la de novo.
- A aplicação dentro do agentic CX designer não tem suporte de IaC; ela será feita no console e documentada.
- O conjunto de teste precisa cobrir os dois caminhos, o agente nativo e o fallback.

## Trade-offs

A opção C ganha em segurança e disponibilidade e perde em simplicidade, porque são dois caminhos de autoatendimento para manter. Num contact center real, com volume alto, o fallback do Lex poderia ser simplificado para uma transferência direta à fila depois que o agente nativo acumulasse um histórico de estabilidade. Se a quota do Bedrock fosse liberada e o cliente precisasse de um modelo específico ou de controle fino de prompt, a opção A voltaria a ser considerada para casos pontuais.

## O que mudaria esta decisão

Três cenários mudariam esta decisão:

- Se a instância fosse para o plano Customer Basic, a IA nativa passaria a ser cobrada à parte, e o custo seria reavaliado.
- Se o Connect assistant depender da quota do Bedrock da conta e ela continuar zerada, o AI agent designer fica bloqueado. Nesse caso, a assistência à atendente vira 🔵 conceitual no P11.
- Se o agentic CX designer permitir executar a regra de emergência dentro dele, de forma determinística e auditável, avaliaríamos mover a regra, mas só com teste que comprove zero emergências perdidas.

## Verificações pendentes

1. O Connect assistant e o agente nativo dependem da quota do Bedrock da conta? Será testado na etapa de criação do assistant, com checkpoint.
2. Qual é o timeout de um data request do tipo flow module? A documentação não informa um valor fixo, então vamos medir no teste.
3. A aplicação do designer pode ser exportada para versionar no repositório? A documentação consultada não cita exportação.

## Revisão de 07/12/2026

Esta seção registra o que mudou depois da construção e dos testes do passo 13. O texto original acima fica como histórico da decisão.

### Fallback do erro da IA: fila com mensagem, não o caminho do P10

A decisão original previa que a saída de erro do bloco Agentic CX levasse o contato ao Lex do P10 (RF09). Na construção, o fluxo `AR_CF_Inbound_RecepcaoDigitalIA` ficou com outro desenho: em erro da Recepcionista, o paciente recebe uma mensagem bilíngue fixa dizendo que o assistente está indisponível e que vai passá-lo a um atendente, e vai para a Ares_Fila_Agendamento, com humano.

Em 07/12 o Máximo decidiu manter esse desenho. Os motivos são três. O Lex do P10 já funciona só com o fallback por palavras-chave, porque a quota do Bedrock continua zerada, então ele não acrescenta inteligência ao caminho de erro. Manter dois autoatendimentos de IA ativos dobra o que precisa ser testado e documentado. E o fluxo do P10 continua existindo como rollback do canal inteiro no passo 14, que é o cenário em que ele faz sentido: se a IA nativa estiver instável, o chat volta para o fluxo antigo de uma vez, e não contato por contato.

O trade-off aceito é que, em erro da IA, o paciente perde o autoatendimento e cai direto no humano. Com o volume do laboratório isso é aceitável. Num contact center real, com volume alto, a decisão seria revista olhando a taxa de erro da IA: se ela fosse relevante, um caminho de autoatendimento simples por regras evitaria encher a fila humana.

### Verificações pendentes: resultado

1. **O Connect assistant e o agente nativo não dependem da quota do Bedrock da conta.** Os dois funcionaram com a quota zerada: a Recepcionista atende desde o passo 12, e o agente de apoio AR_AIA_ApoioAtendente foi validado com a ana.ribeiro em 07/12, inclusive chamando a ferramenta ConsultarPreparo e gerando notas. A assistência à atendente deixou de ser risco de ficar 🔵 conceitual.
2. **Timeout do data request do tipo flow module:** configurado em 5.000 ms nos três data requests da aplicação, acima do timeout de 3 segundos das Lambdas e dentro do limite de 1 a 8 segundos da Lambda em módulo. Não houve timeout nos testes; o valor medido em produção fica para a simulação.
3. **A aplicação do designer pode ser exportada:** cada flow sai em JSON por Settings → Advanced → Export, e as traduções saem em CSV pela aba Translations. Os dois estão versionados em `connect/acxd/`, com o ID do workspace trocado por marcador. Não há import automatizado testado, então refazer a aplicação continua sendo procedimento de runbook.

### Outras mudanças desde 01/12

A regra de emergência ficou em dois pontos, os dois determinísticos e com a mesma Lambda por trás: o `AR_MOD_VerificarEmergencia` chamado pelo fluxo sobre a mensagem inicial, antes da IA (Version 3 do fluxo, commit d58de5c), e o guardrail de entrada com o fluxo ARFLSeguranca dentro da aplicação, a cada mensagem digitada. Nos testes, "estou com dor no peito" como mensagem inicial gerou a orientação do SAMU 192 e a fila Prioritário sem passar pela IA.

O ADR-P11-04 registra as decisões sobre texto fixo, idioma da sessão e mensagem inicial.

## Fontes

- Bloco Agentic CX: https://docs.aws.amazon.com/connect/latest/adminguide/agentic-cx-block.html
- Data requests do agentic CX designer: https://docs.aws.amazon.com/connect/latest/adminguide/acxd-data-requests.html
- Bloco Connect assistant: https://docs.aws.amazon.com/connect/latest/adminguide/connect-assistant-block.html
- Lambda no flow (timeout de no máximo 8 segundos): https://docs.aws.amazon.com/connect/latest/adminguide/connect-lambda-functions.html
- Plano Connect Customer: https://docs.aws.amazon.com/connect/latest/adminguide/enable-nextgeneration-amazonconnect.html
