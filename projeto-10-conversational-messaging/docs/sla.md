# SLA de atendimento no chat

Este documento é o acordo de nível de serviço da Ares para o atendimento humano no chat: quanto tempo um paciente pode esperar até um agente assumir a conversa e quanto tempo o agente pode levar para mandar a primeira mensagem. Os números são de laboratório, escolhidos pelo raciocínio de negócio descrito abaixo, não por dados históricos.

## Os indicadores

**Nível de serviço** é o percentual de contatos assumidos dentro de um limite de tempo. "80% em até 3 minutos" quer dizer que, de cada cem pacientes que entraram na fila, pelo menos oitenta foram assumidos antes de três minutos. É o indicador do SLA.

**ASA** (average speed of answer) é a média de espera de quem foi atendido. Ajuda a ver tendência, mas esconde os casos ruins.

**Tempo médio de espera** inclui quem desistiu e mostra a experiência de todos.

**Primeira resposta** é o tempo entre o agente assumir o chat e mandar a primeira mensagem. No chat, assumir não é responder, porque o agente divide a atenção entre várias conversas.

**AHT** (average handle time) é a duração do atendimento. Não faz parte do SLA, mas define quantos agentes cada fila precisa para cumpri-lo.

Na voz o paciente fica preso na linha, e os limites de mercado são curtos, como 80% em até 20 segundos. No chat ele pode fazer outra coisa enquanto espera e tolera alguns minutos; em troca, o chat precisa do segundo limite, o da primeira resposta.

## SLA por fila

| Fila (nome no console) | Nível de serviço | Primeira resposta | Motivo |
|---|---|---|---|
| Ares_Fila_Atendimento_Prioritario | 90% em até 1 minuto | até 1 minuto | Urgência alta, emergências já orientadas e casos que o bot não deve resolver |
| Ares_Fila_Agendamento | 80% em até 3 minutos | até 1 minuto | Gera receita; quem desiste costuma marcar em outra clínica |
| Ares_Fila_Resultados_Exames | 80% em até 5 minutos | até 1 minuto | O resultado já existe e a conversa é rápida |
| Ares_Fila_Financeiro_Convenios | 80% em até 5 minutos | até 1 minuto | Sem risco clínico, conversas longas |

Emergências recebem a orientação do SAMU antes de entrar em fila, e só depois vão para o Prioritário, para alguém conferir o caso.

## Onde o SLA vive no Connect

No Amazon Connect, o nível de serviço não é uma configuração da fila. É uma métrica, cujo limite de tempo é escolhido na consulta, nos relatórios, nos dashboards e na API GetMetricDataV2. Por isso criei uma métrica personalizada por fila, em Dashboards and reports > Custom metrics, pelo método Service level configuration:

| Métrica | Limite | Exclui |
|---|---|---|
| AR_SL_Prioritario_1min | 60 s | abandonos em até 30 s |
| AR_SL_Agendamento_3min | 180 s | abandonos em até 30 s |
| AR_SL_Resultados_5min | 300 s | abandonos em até 30 s |
| AR_SL_Financeiro_5min | 300 s | abandonos em até 30 s |

O nome junta a fila e o limite: o SLA de uma fila muda sem afetar as outras, e o limite no nome denuncia se alguém aplicar a métrica errada num widget. Quem desiste em menos de 30 segundos sai do cálculo porque saiu por conta própria, não por demora da Ares.

Pelo registro do CloudTrail, o Connect monta cada métrica como `100 * SUM(M1) / SUM(M2)`, em que M1 é `CONTACTS_HANDLED` com `QUEUE_TIME_MS` menor ou igual ao limite e M2 é `CONTACTS_QUEUED` excluindo `ABANDON_TIME_MS` menor ou igual a 30000. É o formato que será usado quando as métricas forem para infraestrutura como código.

## Painel AR_DASH_SLA_Chat

```mermaid
flowchart TB
    subgraph Painel[AR_DASH_SLA_Chat · canal Chat · últimas 8 horas]
        R[Resumo da operação<br/>volume · primeira resposta · AHT · ASA]
        T[SLA do chat por fila<br/>uma coluna AR_SL_* por fila, com cores]
        subgraph Graficos[ ]
            V[Volume de chats]
            A[Tempo de espera na fila · ASA]
        end
    end
    R --> T --> Graficos
```

As cores seguem o SLA: verde quando atinge a meta da fila, amarelo até 10 pontos abaixo (zona de risco) e vermelho abaixo disso. No Prioritário, verde a partir de 90% e amarelo a partir de 80%; nas demais filas, verde a partir de 80% e amarelo a partir de 70%. A primeira resposta tem a mesma meta em todas as filas e por isso é o único cartão do resumo com cor: verde até 60 s, amarelo até 90 s, vermelho acima.

Como ler a tabela: o widget aplica as mesmas colunas a todas as filas, mas só a coluna da própria fila vale para ela. A linha do Prioritário se lê em AR_SL_Prioritario_1min, a do Financeiro em AR_SL_Financeiro_5min. O volume deve ser lido junto: com poucos contatos, um atraso muda muito o percentual.

O ASA ficou sem cor de propósito. Ele não tem meta neste documento, e colorir com um limite inventado criaria uma segunda definição de "bom" que poderia contradizer o SLA. Em painel de operação, cor indica estado.

Escolhas e limitações registradas: o cartão Avg. agent greeting time ficou sem valor porque, pela documentação, só existe para contatos analisados pelo conversational analytics, que não está ligado; foi trocado pelo Avg. agent first response time. O painel Dashboard summary, que gera resumo por IA, nunca exibiu conteúdo nesta instância; a documentação o descreve como preview.

## Medições de teste

Com 10 chats de teste nas últimas 8 horas: Prioritário com 3 contatos e 67%, em vermelho, por causa de um chat deixado esperando de propósito; Agendamento e Resultados com 1 contato cada e 100%; Financeiro com 5 contatos e 83%, dentro do SLA; ASA de 57 segundos e primeira resposta média de 12 segundos. São dados de laboratório e servem para validar o cálculo e as cores, não para avaliar a operação.

## Relação com os flows

O `AR_CF_Queue_Chat` envia até três atualizações de posição, a cada dois minutos, o que cobre a espera do maior limite desta tabela. Se algum SLA aumentar, o número de atualizações aumenta junto.

## Expectativa de tempo para o paciente (conceitual)

A ideia era dizer na boas-vindas da fila quanto tempo a espera costuma levar. Ficou de fora: o SLA é uma meta para 80% ou 90% dos pacientes, não uma garantia, e numa fila cheia a promessa fixa frustraria mais do que ajudaria. A versão correta usaria o tempo estimado de espera da fila devolvido pelo Get metrics, com mensagens por faixa, quando houver volume para a estimativa ser estável.

## Fora do escopo por enquanto

SLA de voz, retorno da ouvidoria em até 24 horas, alerta de SLA em risco antes da violação e overflow automático no roteamento.
