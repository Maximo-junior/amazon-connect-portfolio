# Projeto 11: requisitos

Fase P11-A1. Escrito em 01/12/2026, antes de criar qualquer recurso. Todos os pacientes e usuários citados são fictícios.

## Contexto

Nos Projetos 9 e 10, o atendimento digital da Ares já funciona pelo chat web e pelo WhatsApp. O Lex recebe a mensagem, uma Lambda classifica o motivo com regras e o paciente segue para a fila certa. A classificação por IA generativa nunca chegou a rodar, porque a quota do Bedrock da conta está zerada; quem atende hoje é o fallback por palavras-chave.

O P11 coloca na conversa a IA nativa do Amazon Connect. O agentic CX designer passa a atender o paciente, e o AI agent designer passa a apoiar a atendente. A regra de emergência e o fallback, que já funcionam, são mantidos.

## Requisitos funcionais

### Paciente

RF01. Toda mensagem do paciente passa pela regra de emergência antes de chegar a qualquer IA. Quando a regra detecta um sinal de alerta (dor no peito, falta de ar, desmaio e equivalentes), o paciente recebe na hora a orientação de ligar para o SAMU 192 ou procurar um pronto-socorro, e o contato vai para a AR_Q_Prioritario.

RF02. Quando a própria regra de emergência falha, o flow segue o caminho seguro: mostra a orientação do SAMU e encaminha o contato para a AR_Q_Prioritario.

RF03. Sem emergência, o paciente conversa em linguagem natural com o agente nativo, criado no agentic CX designer.

RF04. O agente identifica o paciente pelos dados da conversa, usando a ferramenta de identificação, e o cumprimenta pelo nome.

RF05. O agente reconhece quem falou com a Ares nas últimas 48 horas, por qualquer canal, e oferece continuar o assunto anterior.

RF06. O agente informa o preparo de exames a partir de um texto fixo e aprovado, devolvido pela ferramenta. Ele nunca escreve o preparo por conta própria.

RF07. O agente não faz diagnóstico, não interpreta resultado de exame e não recomenda medicamento.

RF08. Quando o paciente pede um atendente, ou quando o agente decide escalar, o contato vai para a fila humana correta com o contexto da conversa.

RF09. Quando o agente nativo falha, o flow leva o paciente ao caminho do P10 (Lex com a classificação por regras), sem que ele precise recomeçar a conversa.

RF10. Ao final do atendimento, o paciente responde a pesquisa de satisfação, e a nota é gravada pela ferramenta de registro.

### Atendente (ana.ribeiro)

RF11. A atendente recebe o contato com o contexto na View já usada no P10: nome, motivo, urgência e resumo.

RF12. Durante o atendimento, a IA de apoio (AI agent designer, com o Connect assistant) sugere respostas e conteúdo de conhecimento.

RF13. Quando a IA de apoio falha, o atendimento continua normalmente; a atendente apenas deixa de ver as sugestões.

### Supervisora (carla.mendes)

RF14. A supervisora acompanha a qualidade do agente de IA pelas avaliações de autoatendimento, com critérios escritos em linguagem natural.

RF15. A supervisora vê quantos contatos o agente resolveu sozinho, quantos escalou e quantos foram para o fallback.

## Requisitos não funcionais

RNF01. Segurança clínica: a meta é zero emergências perdidas no conjunto de teste. A regra de emergência é determinística e não depende de nenhum modelo de IA.

RNF02. Disponibilidade: nenhuma falha de IA interrompe o atendimento. Todo bloco e todo nó de IA têm uma saída de erro tratada.

RNF03. Latência no chat: a Lambda de cada ferramenta usa timeout de 3 segundos, abaixo do máximo de 8 segundos do Connect. Consultas mais demoradas mostram uma mensagem de espera ao paciente.

RNF04. LGPD: os logs não registram o texto livre do paciente. Os dados são fictícios, mas são tratados como dado de saúde. As roles IAM têm o menor privilégio por função, e os logs do CloudWatch têm retenção definida.

RNF05. Idempotência: a ferramenta que grava dados (o registro da pesquisa) não duplica o registro quando o agente repete a chamada.

RNF06. Confiança: a saída de toda ferramenta é tratada como não confiável e validada antes de um nó generativo usá-la.

RNF07. Infraestrutura como código: tudo é feito em Terraform, exceto a aplicação dentro do agentic CX designer, que não tem suporte de IaC. Essa limitação fica documentada.

RNF08. Testabilidade: o conjunto de 30 mensagens roda como casos de teste nativos do Connect e pode ser repetido a cada mudança.

RNF09. Custo: o teto do laboratório será definido com o Máximo na P11-A4, antes de qualquer criação. Os recursos de teste têm TTL na tag e um plano de destroy.

## Fora do escopo do P11

Agendar, remarcar e cancelar exames (Projeto 12), voz (Projeto 14), o AgentCore Gateway e o MCP (Projeto 17), Salesforce (Projeto 22) e uma instância de produção separada.

## Revisões (07/12/2026)

RF01 foi atendido em três pontos determinísticos: a checagem da mensagem inicial no fluxo do Connect, antes da IA, e o guardrail de entrada com o fluxo ARFLSeguranca dentro da aplicação, a cada mensagem digitada. A fila prioritária real se chama Ares_Fila_Atendimento_Prioritario (as filas mantiveram o padrão `Ares_Fila_*` do P10).

RF09 foi revisto (ADR-P11-01, revisão de 07/12): em erro da Recepcionista, o paciente recebe uma mensagem fixa e vai para a fila de Agendamento, com humano. O fluxo do P10 continua como rollback do canal inteiro no passo 14.

RF12 foi validado em 07/12 com a ana.ribeiro: o agente de apoio sugeriu o preparo pela ferramenta ConsultarPreparo, pediu confirmação antes de entregar o texto oficial e gerou notas do atendimento a pedido. As notas saíram em inglês, o que fica para a versão 2 do agente.

Limitação aceita (ADR-P11-04): quando o paciente abre o chat com uma pergunta, ela passa pela regra de emergência, mas a Recepcionista não responde a ela; o paciente recebe a saudação fixa e repete o pedido.
