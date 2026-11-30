# Arquitetura

## Visão geral

O paciente conversa com a Ares pelo chat web. Todo contato entra pelo flow `Ares_Fluxo_Recepcao_Digital-_v2`, que identifica o paciente, entende o pedido, aplica a regra de segurança clínica, marca o contato e decide a fila. A partir daí, três outros flows assumem cada momento do contato: a espera na fila, a tela da agente e o encerramento.

![Arquitetura](../diagrams/png/arquitetura-p10.png)

```mermaid
flowchart LR
    subgraph Canal
        P([Paciente<br/>chat web])
    end
    subgraph Connect[Amazon Connect]
        E[Ares_Fluxo_Recepcao_Digital-_v2<br/>entrada]
        FQ[AR_CF_Queue_Chat<br/>espera]
        G[AR_FL_Guia_Atendente<br/>tela da agente]
        D[AR_CF_Disconnect_Pesquisa_CSAT_NPS<br/>encerramento]
        Q[[Filas<br/>Agendamento · Resultados<br/>Financeiro · Prioritário]]
        H[(Horários<br/>Ares_Horario_Comercial<br/>herda AR_HO_Feriados_Nacionais)]
        M[Métricas AR_SL_*<br/>AR_DASH_SLA_Chat]
    end
    subgraph Integração
        LEX[Amazon Lex V2<br/>AR_BOT_Recepcao]
        L1[AR_LF_Paciente_Identificar]
        L2[AR_LF_Recepcao_Classificar]
        L3[AR_LF_Pesquisa_Registrar]
        T1[(AR_TB_Pacientes)]
        T2[(AR_TB_Pesquisas)]
        BR[Amazon Bedrock + Guardrail]
    end
    P --> E
    E --> LEX
    E --> L1 --> T1
    E --> L2
    L2 -. quota zero .-> BR
    E --> H
    E --> Q
    Q --> FQ
    Q --> G
    G --> A([Agente Ana])
    A --> D --> L3 --> T2
    Q --> M --> S([Supervisor])
```

## Sequência do atendimento

```mermaid
sequenceDiagram
    autonumber
    actor P as Paciente
    participant F as Flow de entrada
    participant LX as Lex (AR_BOT_Recepcao)
    participant LI as AR_LF_Paciente_Identificar
    participant LC as AR_LF_Recepcao_Classificar
    participant FQ as AR_CF_Queue_Chat
    actor A as Agente Ana
    participant FD as Flow de desconexão

    P->>F: abre o chat
    F->>P: pede o número do paciente
    P->>LX: "1001"
    F->>LI: busca o cadastro
    LI-->>F: nome, convênio, pendências
    F->>P: "Olá, Carlos Eduardo! Como posso ajudar?"
    P->>LX: pedido em texto livre
    F->>LC: classifica motivo e urgência
    Note over LC: 1º lista de sinais de alerta<br/>2º IA (bloqueada pela quota)<br/>3º fallback por palavras-chave
    LC-->>F: intenção, fila, urgência, emergência, resumo
    F->>F: grava atributos e contact tags
    alt emergência
        F->>P: orientação do SAMU 192
        F->>F: fila Prioritário, urgência ALTA
    end
    F->>F: confere o horário da fila
    F->>FQ: transfere para a fila
    loop até 3 vezes, a cada 2 minutos
        FQ->>P: posição na fila
    end
    A->>P: assume o chat com a ficha na tela
    A->>FD: encerra o chat
    FD->>P: CSAT (1 a 5) e NPS (0 a 10)
```

## Ciclo do contato e os quatro flows

![Ciclo do contato](../diagrams/png/ciclo-do-contato-4-flows.png)

Cada tipo de flow roda num momento diferente do contato, e o flow de entrada liga os outros três por blocos de evento. Separar assim deixa cada flow pequeno, fácil de testar e de mudar sem mexer nos outros.

| Momento | Flow | Tipo | Como é ligado |
|---|---|---|---|
| Paciente chega | `Ares_Fluxo_Recepcao_Digital-_v2` | Contact flow (inbound) | Flow de entrada do chat |
| Espera na fila | `AR_CF_Queue_Chat` | Customer queue flow | Evento Customer queue |
| Agente atende | `AR_FL_Guia_Atendente` | Flow de guia (view) | Evento Default agent UI |
| Chat encerrado | `AR_CF_Disconnect_Pesquisa_CSAT_NPS` | Disconnect flow | Evento Customer remaining |

## Fronteiras e falhas

Toda chamada externa do flow de entrada tem um caminho de erro que mantém o paciente atendido. Se a identificação falhar, o paciente recebe uma mensagem e pode tentar de novo. Se a classificação falhar, o flow grava atributos de segurança, manda a orientação do SAMU e transfere para a fila Prioritário. Se a verificação de horário der erro, o flow segue pelo caminho aberto. Se a marcação das tags falhar, o atendimento continua. Nas pesquisas, todas as saídas de erro seguem adiante, e o paciente nunca fica preso.
