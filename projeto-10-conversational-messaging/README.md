# Projeto 10 · Ares Conversational Messaging

![Capa do Projeto 10](diagrams/png/capa-p10.png)

Projeto de portfólio do Ecossistema Ares Saúde, uma rede de saúde fictícia que uso para estudar e demonstrar Amazon Connect. Tudo aqui roda num laboratório, numa conta AWS pessoal, com pacientes e dados fictícios. Não é um sistema em produção nem trabalho feito para cliente.

No Projeto 9 montei a porta de entrada digital: o paciente se identifica no chat e é encaminhado para a fila certa. No Projeto 10 o objetivo foi transformar esse chat numa operação: segurança clínica antes de qualquer IA, fila que informa a posição do paciente, horário e feriados, contact tags, limite de fila, pesquisas CSAT e NPS e um painel de SLA para o supervisor.

## Status

| Item | Status | Onde está documentado |
|---|---|---|
| Segurança clínica com regra determinística antes da IA | 🟢 Implementado e validado | [docs/seguranca-clinica.md](docs/seguranca-clinica.md) |
| Classificação por IA generativa (Bedrock) | 🟡 Implementada no código, bloqueada pela quota da conta | [docs/seguranca-clinica.md](docs/seguranca-clinica.md) |
| Caminho de erro da Lambda de classificação | 🟢 Implementado e validado | [docs/flows.md](docs/flows.md) |
| Posição na fila sem Lambda | 🟢 Posição 1 validada; posições 2, 3 e 4+ implementadas | [ADR P10-02](docs/adr/ADR-P10-02-posicao-na-fila.md) |
| Fora do horário e feriados por herança | 🟢 Implementado e validado | [ADR P10-01](docs/adr/ADR-P10-01-feriados-por-heranca.md) |
| Feriados móveis (Sexta-feira Santa) | 🔵 Conceitual | [ADR P10-01](docs/adr/ADR-P10-01-feriados-por-heranca.md) |
| Contact tags | 🟢 Implementado e validado | [docs/contact-tags.md](docs/contact-tags.md) |
| Limite de contatos na fila | 🟢 Implementado e validado | [docs/flows.md](docs/flows.md) |
| Respostas rápidas para a agente | 🟢 Implementado e validado | [connect/config/recursos-connect.md](connect/config/recursos-connect.md) |
| Pesquisas CSAT e NPS em tabela única | 🟢 Implementado e validado | [docs/pesquisas-csat-nps.md](docs/pesquisas-csat-nps.md) |
| SLA por fila, métricas e painel do supervisor | 🟢 Implementado e validado com dados de teste | [docs/sla.md](docs/sla.md) |
| Expectativa de tempo de espera para o paciente | 🔵 Conceitual | [docs/sla.md](docs/sla.md) |
| Teste A/B da mensagem de boas-vindas | 🔵 Conceitual | [docs/limitacoes-e-proximos-passos.md](docs/limitacoes-e-proximos-passos.md) |
| Menu interativo (ListPicker) | 🟡 Investigado e pausado, retomado no P12 | [connect/interactive-templates](connect/interactive-templates/README.md) |

Legenda: 🟢 implementado · 🟡 simulado, bloqueado ou parcial · 🔵 conceitual.

## Arquitetura

![Arquitetura do Projeto 10](diagrams/png/arquitetura-p10.png)

```mermaid
flowchart LR
    P([Paciente no chat web]) --> C[Amazon Connect<br/>flow de entrada]
    C --> L1[AR_LF_Paciente_Identificar] --> T1[(AR_TB_Pacientes)]
    C --> BOT[Amazon Lex<br/>AR_BOT_Recepcao]
    C --> L2[AR_LF_Recepcao_Classificar]
    L2 -. bloqueado pela quota .-> BR[Amazon Bedrock<br/>+ Guardrail]
    C --> Q[Filas por motivo]
    Q --> FQ[AR_CF_Queue_Chat<br/>posição na fila]
    Q --> A[Agente Ana<br/>ficha do paciente]
    A --> D[AR_CF_Disconnect_Pesquisa_CSAT_NPS]
    D --> L3[AR_LF_Pesquisa_Registrar] --> T2[(AR_TB_Pesquisas)]
    Q --> S[Supervisor<br/>AR_DASH_SLA_Chat]
```

Os detalhes, o diagrama de sequência e o ciclo do contato estão em [docs/arquitetura.md](docs/arquitetura.md).

## Estrutura do repositório

```
projeto-10-conversational-messaging/
├── README.md
├── CHANGELOG.md
├── docs/
│   ├── arquitetura.md
│   ├── flows.md
│   ├── seguranca-clinica.md
│   ├── contact-tags.md
│   ├── pesquisas-csat-nps.md
│   ├── sla.md
│   ├── troubleshooting.md
│   ├── finops.md
│   ├── limitacoes-e-proximos-passos.md
│   └── adr/
├── diagrams/            # Mermaid (.mmd) e imagens (png/)
├── connect/
│   ├── flows/           # JSON exportado do Connect, sanitizado
│   ├── config/          # filas, horários, métricas e painel
│   └── interactive-templates/
├── lambda/              # código e README de cada função
├── scripts/             # sanitização de flows e checagem de segredos
├── tests/               # casos de teste executados
└── evidence/            # imagens sanitizadas
```

## Serviços usados

Amazon Connect (chat, flows, filas, horários, contact tags, métricas personalizadas e dashboards), Amazon Lex V2, AWS Lambda (Python 3.13), Amazon DynamoDB em modo on-demand, Amazon Bedrock com Guardrails (código pronto, bloqueado pela quota), Amazon CloudWatch Logs e AWS CloudTrail para investigação.

## Segurança e dados

Todos os pacientes são fictícios (1001 Carlos Eduardo Mendes, 1002 Mariana Souza Costa, 1003 Beatriz Lima Rocha). Os JSON dos flows passam por [scripts/sanitizar_flow.py](scripts/sanitizar_flow.py) antes do commit, e o [scripts/verificar_segredos.sh](scripts/verificar_segredos.sh) procura account ID, ID de instância e chaves de acesso no repositório. A Lambda de pesquisa não grava o texto livre do paciente, só a nota, e a Lambda de classificação registra no log apenas a regra acionada, nunca a mensagem.

## Vídeo de demonstração

O vídeo com as cenas do projeto está publicado em: `<https://www.linkedin.com/in/maximojunior/>`.

## Limitações conhecidas

A quota do Amazon Bedrock nesta conta está em zero para todos os modelos, um problema conhecido de contas novas. Por isso a classificação de motivo, urgência e resumo vista no chat e na ficha da agente vem do fallback por palavras-chave, e não da IA. A arquitetura foi desenhada para isso: a regra de segurança e o roteamento funcionam sem o modelo. As demais limitações e o destino de cada pendência estão em [docs/limitacoes-e-proximos-passos.md](docs/limitacoes-e-proximos-passos.md).
