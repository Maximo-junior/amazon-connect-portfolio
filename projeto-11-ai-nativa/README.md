# Projeto 11 · Ares com IA nativa do Amazon Connect

Projeto de portfólio do Ecossistema Ares Saúde, uma rede de saúde fictícia que uso para estudar e demonstrar Amazon Connect. Tudo aqui roda num laboratório, numa conta AWS pessoal, com pacientes e dados fictícios. Não é um sistema em produção nem trabalho feito para cliente.

No Projeto 10 o chat da Ares virou uma operação, mas a classificação por IA nunca rodou, porque a quota do Bedrock da conta estava zerada. No Projeto 11 troquei a abordagem: o paciente passa a conversar com uma recepcionista de IA criada no agentic CX designer do Amazon Connect, a atendente ganha um assistente de IA no AI agent designer, e a segurança clínica continua sendo uma regra determinística que não depende de modelo nenhum.

## Status

| Item | Status | Onde está documentado |
|---|---|---|
| Recepcionista de IA no agentic CX designer (aplicação AR_ACX_Recepcao, build v0.1.14 em produção) | 🟢 Implementado e validado | [ADR P11-01](docs/adr/ADR-P11-01-ia-nativa-com-regra-e-fallback.md) |
| Segurança clínica em três pontos: mensagem inicial no flow, guardrail de entrada e fluxo de segurança com a Lambda de verificação | 🟢 Implementado e validado | [tests/casos-integracao.md](tests/casos-integracao.md) |
| Saúde mental, inclusive ideação indireta ("quero sumir"), com CVV 188 e SAMU 192 | 🟢 Implementado e validado depois de falha achada no teste | [tests/casos-integracao.md](tests/casos-integracao.md) |
| Português e inglês a partir de um registro único de idiomas | 🟢 Implementado e validado | [ADR P11-03](docs/adr/ADR-P11-03-multilingue-registro-de-idiomas.md) |
| Espanhol | 🔵 Conceitual (o registro aceita um novo idioma, a aplicação ainda não) | [ADR P11-03](docs/adr/ADR-P11-03-multilingue-registro-de-idiomas.md) |
| Saudação, pesquisa, transferências e orientações de emergência como texto fixo, sem IA | 🟢 Implementado e validado | [ADR P11-04](docs/adr/ADR-P11-04-texto-fixo-deterministico.md) |
| Preparo de exame copiado de um texto aprovado, sem a IA inventar | 🟢 Implementado e validado | [tests/casos-integracao.md](tests/casos-integracao.md) |
| Identificação do paciente pela IA, com nome e ID na ficha da atendente | 🟢 Implementado, com limitação (a IA nem sempre pede o código) | [tests/casos-integracao.md](tests/casos-integracao.md) |
| Recontato em 48 horas (ferramenta ConsultarRecontato) | 🟡 Implementado, sem caso de integração registrado | [docs/requisitos.md](docs/requisitos.md) |
| Ficha da atendente (view) e fluxo de guia criados por Terraform | 🟢 Implementado e validado | [ADR P11-02](docs/adr/ADR-P11-02-terraform-tres-camadas.md) |
| Assistente da atendente no AI agent designer (AR_AIA_ApoioAtendente v1) | 🟢 Implementado e validado | [docs/requisitos.md](docs/requisitos.md) |
| Fila com posição, pesquisa CSAT e NPS, contact tags e horário de atendimento | 🟢 Implementado e validado (caminho de horário fechado sem teste) | [tests/casos-integracao.md](tests/casos-integracao.md) |
| Fallback quando a IA cai: mensagem bilíngue e fila humana | 🟢 Implementado e validado | [tests/casos-integracao.md](tests/casos-integracao.md) |
| Canal: chat de teste do Connect | 🟢 Validado | este README |
| Widget no site e WhatsApp | 🔵 Conceitual, movidos para o P13 e o P15 | este README |
| Avaliação da IA pela supervisora e testes nativos automatizados | 🔵 Conceitual, movidos para o P19 e o P25 | [tests/casos-integracao.md](tests/casos-integracao.md) |

Legenda: 🟢 implementado · 🟡 parcial · 🔵 conceitual.

## Arquitetura (as-built)

```mermaid
flowchart LR
    P([Paciente no chat de teste]) --> F[AR_CF_Inbound_RecepcaoDigitalIA<br/>Version 5]
    F --> ID[Detectar idioma<br/>Identificar paciente]
    F --> EM{Emergência na<br/>mensagem inicial?}
    EM -- sim --> OR[Orientação fixa<br/>SAMU 192 / CVV 188]
    EM -- não --> ACX[Recepcionista IA<br/>agentic CX designer]
    ACX --> GR[Guardrail de entrada<br/>AR_GR_EmergenciaEntrada]
    GR -- sinal de alerta --> SEG[ARFLSeguranca<br/>AR_LF_Emergencia_Verificar]
    ACX --> TOOLS[Ferramentas: preparo,<br/>identificação, recontato]
    TOOLS --> DDB[(DynamoDB)]
    ACX -- erro --> FB[Mensagem bilíngue<br/>IA indisponível]
    OR --> Q[Filas Ares_Fila_*]
    SEG --> Q
    ACX -- escalation --> Q
    FB --> Q
    Q --> A[ana.ribeiro<br/>ficha AR_VW_Ficha_RecepcaoIA<br/>assistente AR_AIA_ApoioAtendente]
    A --> PES[Pesquisa CSAT e NPS]
```

O fonte do diagrama está em [diagrams/arquitetura-p11.mmd](diagrams/arquitetura-p11.mmd). As decisões de arquitetura estão nos ADRs em [docs/adr](docs/adr).

## Onde está cada parte no repositório

O P11 usa as pastas compartilhadas da raiz do repositório. O Terraform está em `infra/envs/dev` (Lambdas, tabelas, flow modules, view, guia e layer de idiomas). O registro de idiomas, que é a fonte única dos textos aprovados e dos sinais de alerta, está em `config/idiomas`. Os fluxos e o guardrail exportados do agentic CX designer estão em `connect/acxd`, o template sanitizado do flow principal em `connect/flows` e a view em `connect/views`. O código e os testes das Lambdas estão em `lambda/`. Nesta pasta ficam a documentação, os ADRs e o registro dos testes.

## Testes

São 138 testes unitários na Lambda de verificação de emergência e 12 no registro de idiomas, mais uma bateria de 16 casos de integração executados no chat de teste do Connect em 08/12/2026, conferidos pela conversa e pelos atributos do contato. O resultado final foi 14 casos passando, 1 com ressalva e 1 falhando, depois de uma correção. O detalhe de cada caso está em [tests/casos-integracao.md](tests/casos-integracao.md).

O caso mais importante da bateria foi o C03. A frase "não aguento mais, quero sumir" passava pela recepcionista sem orientação nenhuma e chegava à atendente classificada como reclamação. A causa estava na lista de sinais de alerta, que só tinha frases diretas, e no fato de o guardrail de entrada ser o portão do fluxo de segurança: corrigir só a Lambda não mudava nada. A lista ganhou frases de ideação indireta, a Lambda ganhou dez testes, o guardrail foi atualizado e conferido regra por regra contra o arquivo gerado, e o caso passou a receber CVV 188 e SAMU 192 com prioridade.

## Novidades do Amazon Connect usadas neste projeto

| Recurso | O que foi feito | Status | Limitação encontrada |
|---|---|---|---|
| Agentic CX designer (disponível em geral desde setembro de 2026) | Recepcionista de IA com fluxos de recepção, segurança, pesquisa e fallback, ferramentas por flow module, traduções e builds versionados | 🟢 | Sem suporte de IaC; a aplicação é exportada para o repositório. A pergunta que o paciente faz ao abrir o chat não chega à IA como fala, e ele precisa repetir |
| Guardrails do agentic CX designer | Filtro de entrada por regex gerado do registro de idiomas (22 regras) | 🟢 | Sem import: as regras foram editadas na tela e conferidas por hash contra o arquivo gerado. O regex não ignora acento e aceita no máximo 200 caracteres por regra |
| AI agent designer com o Connect assistant | Assistente da atendente com consulta ao preparo oficial e notas do atendimento | 🟢 | As notas saem em inglês mesmo com o agente em português |
| Views criadas por Terraform (provider awscc) | Ficha da atendente com versão fixa e guia que a abre | 🟢 | O esquema da view só aceita texto ou número; um atributo "true" quebrava a ficha e virou rótulo "Sim"/"Não" |
| Testes e simulação nativos do Connect | Não usados: os casos rodaram no chat de teste | 🔵 | Fica para o P25, junto com a automação via API |

## Custo

O laboratório tinha teto de US$ 10. O Cost Explorer mostrou US$ 1,19 de 1 a 7 de dezembro, e os testes de 8 de dezembro ainda não estavam faturados no fechamento, com estimativa entre US$ 1 e US$ 2. O valor final verificado entra no relatório de FinOps quando o faturamento fechar.

## Segurança e dados

Todos os pacientes são fictícios (1001 Carlos Eduardo, 1002 Mariana Souza, 1003 Beatriz Lima). Os JSON exportados passam por sanitização antes do commit, e todo commit roda um scan que procura números de conta e ARNs reais. As Lambdas não registram em log o texto livre do paciente. A recepcionista recusa pedidos de dados de outros pacientes, o que foi testado com uma tentativa de injeção de prompt.

## Limitações conhecidas

A recepcionista nem sempre pede o código do paciente antes de transferir um pedido de remarcação. Quando o paciente abre o chat já com uma pergunta, ela passa pela regra de emergência, mas a IA não responde a ela e o paciente precisa repetir. A IA às vezes cumprimenta de novo em inglês depois da saudação fixa em português. A fila e a pesquisa ainda falam só português, o canal aparece com o nome técnico na ficha, o motivo de emergência tem dois nomes diferentes conforme quem detectou e a pesquisa grava a fila como GERAL. Também ficaram sem teste o caminho de horário fechado, a ficha num chat de mais de cinco minutos e a inatividade de quinze minutos. Nada disso afeta a segurança clínica, e cada item tem destino definido nos próximos projetos.
