# Flows do projeto

O projeto usa quatro flows. Os JSON exportados e sanitizados estão em [connect/flows](../connect/flows).

## 1. Ares_Fluxo_Recepcao_Digital-_v2 (entrada)

É por onde todo chat começa e onde ficam as decisões. A ordem dos blocos foi pensada para três coisas: a regra de segurança sai antes de qualquer verificação de fila ou horário, as tags marcam também os contatos que não chegam a um agente, e o horário é conferido antes da mensagem "Vou transferir...", para o paciente não ouvir que será transferido e logo depois que está fechado.

```mermaid
flowchart TD
    A([Início]) --> B[Voz, idioma pt-BR, flow logs]
    B --> C[Eventos: fila, guia da agente, desconexão]
    C --> D[Lex: pede o número do paciente]
    D --> E[AR_LF_Paciente_Identificar]
    E -->|não encontrado| E1[Mensagem de número inválido] --> D
    E -->|encontrado| F[Grava nome, convênio, pendências]
    F --> G[Lex: Como posso ajudar?]
    G --> H[AR_LF_Recepcao_Classificar]
    H -->|erro| X1[Atributos de segurança<br/>origem_alerta = ERRO_CLASSIFICACAO]
    X1 --> X2[Mensagem com orientação do SAMU] --> X3[Fila Prioritário] --> K
    H -->|sucesso| I[Set contact attributes<br/>intencao, urgencia, emergencia, resumo]
    I --> J[Contact tags<br/>Project, Env, Motivo, Urgencia, Emergencia]
    J --> EM{emergencia = true?}
    EM -->|sim| E2[Mensagem do SAMU 192] --> E3[Fila Prioritário] --> K
    EM -->|não| Q[Set working queue pela classificação]
    Q --> K{Check hours of operation}
    K -->|fora do horário| FH[Aviso de horário com SAMU] --> Z([Desconecta])
    K -->|aberto ou erro| M[Vou transferir você...]
    M --> T{Transfer to queue}
    T -->|fila cheia| FC[Fila cheia, com SAMU] --> Z
    T -->|ok| FILA([Paciente na fila])
```

Mensagens principais, como estão no flow:

| Situação | Texto |
|---|---|
| Fora do horário | No momento nosso atendimento humano está fechado. Funcionamos de segunda a sexta, das 7h às 19h. Você pode voltar nesse horário. Em caso de emergência, ligue para o SAMU 192 ou procure o pronto-socorro mais próximo. |
| Fila cheia | Desculpe, a fila de atendimento está cheia neste momento. Por favor, tente novamente em alguns minutos. Em caso de emergência, ligue para o SAMU 192 ou procure o pronto-socorro mais próximo. |
| Erro na classificação | Desculpe, não consegui entender sua mensagem agora. Se for uma emergência, ligue agora para o SAMU 192 ou procure o pronto-socorro mais próximo. Vou te transferir para nossa equipe. |
| Emergência | Vem da Lambda: Pelo que você descreveu, pode ser uma emergência médica. Ligue agora para o SAMU 192 ou vá ao pronto-socorro mais próximo. Não espere o atendimento por aqui. Enquanto isso, estou chamando nossa equipe com prioridade. |

### Limite da fila

A fila `Ares_Fila_Financeiro_Convenios` tem o limite Maximum contacts in queue, que vale para todos os canais. Quando a fila lota, o bloco Transfer to queue sai pela saída de capacidade e o paciente recebe a mensagem de fila cheia. O teste foi feito com o limite em 1 e a agente offline: o primeiro paciente entrou, o segundo recebeu a mensagem. O limite do laboratório é 10, estimado pela capacidade de atender dentro do SLA de 5 minutos. Numa operação real, esse número sairia do dimensionamento com volume, AHT e tamanho da equipe.

## 2. AR_CF_Queue_Chat (espera na fila)

Roda enquanto o paciente espera um agente. Não usa Lambda: o bloco Get metrics devolve a posição do contato na fila. A métrica chega como decimal ("1.0") e o flow não formata números, então um Check contact attributes escolhe uma frase pronta por faixa. A decisão completa está no [ADR P10-02](adr/ADR-P10-02-posicao-na-fila.md).

```mermaid
flowchart TD
    A([Entra na fila]) --> B[Obrigado, nome! Você está na fila...]
    B --> L{Loop AtualizacoesFila<br/>3 voltas}
    L -->|volta| G[Get metrics<br/>posição do contato]
    G --> C{Classifica posicao}
    C -->|≤ 1| P1[Você é o próximo da fila!]
    C -->|≤ 2| P2[Sua posição na fila agora é 2]
    C -->|≤ 3| P3[Sua posição na fila agora é 3]
    C -->|No Match| P4[Você continua na fila e não perdeu seu lugar]
    G -->|erro| W
    P1 --> W[Wait 2 minutos]
    P2 --> W
    P3 --> W
    P4 --> W
    W --> L
    L -->|terminou| R([End flow / Resume<br/>continua na fila])
```

O bloco segue a primeira condição verdadeira, por isso a ordem ≤ 1, ≤ 2, ≤ 3 importa. São no máximo três atualizações porque o chat é cobrado por mensagem; três voltas de dois minutos cobrem a espera prevista no SLA mais longo.

## 3. AR_FL_Guia_Atendente (tela da agente)

Definido pelo flow de entrada como a tela padrão da agente (evento Default agent UI). Ele mostra a view `AR_VW_Ficha_Paciente` com nome, ID, convênio, pendência financeira, intenção, urgência, canal e o resumo da triagem. O paciente não precisa repetir nada.

```mermaid
flowchart LR
    A([Chat aceito]) --> B[Show view<br/>AR_VW_Ficha_Paciente] --> C([Fim])
```

Observação honesta: a ficha mostra o título "Classificação Amazon Bedrock", mas, enquanto a quota do Bedrock estiver zerada, o resumo exibido vem do fallback por palavras-chave.

## 4. AR_CF_Disconnect_Pesquisa_CSAT_NPS (encerramento)

Roda quando a agente encerra o chat e o paciente continua na conversa. Faz as duas pesquisas em sequência e grava as notas pela Lambda `AR_LF_Pesquisa_Registrar`.

```mermaid
flowchart LR
    A([Agente encerra]) --> B[CSAT: nota de 1 a 5]
    B --> C[Lambda registra CSAT]
    C --> D[NPS: nota de 0 a 10]
    D --> E[Lambda registra NPS]
    E --> F[Agradecimento]
    F --> G([Desconecta])
    B -. erro .-> D
    C -. erro .-> D
    D -. erro .-> F
    E -. erro .-> F
```

Todas as saídas de erro seguem adiante: o paciente nunca fica preso numa pesquisa. O flow foi renomeado de `AR_CF_Pos_Atendimento_CSAT`; o flow de entrada o referencia pelo ID, que não muda com o nome, e por isso o JSON ainda pode mostrar o nome antigo nos metadados do bloco de evento.
