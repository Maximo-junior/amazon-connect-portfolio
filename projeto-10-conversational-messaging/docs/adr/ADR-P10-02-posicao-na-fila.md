# ADR P10-02: Posição na fila do chat com métrica nativa e mensagens por faixa

Status: aceito em 27/11/2026.

## Contexto

O customer queue flow AR_CF_Queue_Chat mostrava apenas uma mensagem fixa de espera. O paciente não sabia se estava perto de ser atendido, e silêncio na fila de chat é um dos motivos clássicos de abandono.

## Opções consideradas

A solução antiga publicada pela AWS usava Lambda e DynamoDB para calcular a posição de cada chat. Hoje o bloco Get metrics devolve a métrica Contact position in queue, por contato, em $.Metrics.Contact.PositionInQueue, quando a opção Get contact metrics está ligada. Ele funciona em customer queue flow e no canal de chat, sem código.

A métrica chega como número decimal (1.0), e o flow não formata números. Para mostrar o número limpo havia duas saídas: uma Lambda que convertesse o valor para inteiro e devolvesse um atributo, ou um Check contact attributes que escolhesse uma frase pronta conforme a faixa da posição.

Para a frequência das atualizações havia três desenhos: a cada minuto sem limite, a cada dois minutos com limite, ou uma única vez com atualização só quando o paciente escrevesse.

## Decisão

O AR_CF_Queue_Chat passou a ter, depois da mensagem de boas-vindas, um bloco Loop (AtualizacoesFila, 3 repetições). Em cada volta, o Get metrics lê a posição do contato no canal Chat e na fila atual, o Check contact attributes Classifica posicao compara o valor com as condições "menor ou igual a 1", "menor ou igual a 2" e "menor ou igual a 3", nessa ordem, e cada saída tem uma mensagem própria: "Você é o próximo da fila!", "Sua posição na fila agora é 2", "Sua posição na fila agora é 3". A saída No Match, para a posição 4 em diante, mostra "Você continua na fila e não perdeu seu lugar". Depois da mensagem, um Wait de 2 minutos devolve o contato ao Loop. Ao fim das três voltas, o flow termina com End flow / Resume e o paciente continua na fila.

## Justificativa

As faixas fixas eliminam o "1.0" sem código, sem custo de Lambda, sem permissão nova de IAM e sem um ponto de falha a mais. A quantidade de mensagens não cresce com o tamanho da fila: são sempre quatro textos. Para quem está muito atrás, o número exato não ajuda e tende a desanimar; contact centers costumam mostrar a posição só quando ela está próxima.

O "menor ou igual" foi escolhido em vez de "igual" porque a comparação numérica não depende de 1.0 ser tratado como 1. A ordem das condições importa, porque o bloco segue pela primeira que bater.

O chat é cobrado por mensagem (a página de preços cita US$ 0,010 por mensagem enviada ou recebida, sem dizer se mensagens automáticas contam; assumimos que contam). Três atualizações a cada dois minutos cobrem a espera esperada para a primeira resposta humana, com no máximo três mensagens extras por paciente. O número de voltas acompanha o SLA de chat definido em [docs/sla.md](../sla.md).

## Erros e falhas

Se o Get metrics falhar (ele dá erro quando não há dados de tempo real), o paciente só não recebe a atualização daquela volta e segue para o Wait. Erros nas mensagens e no Wait também voltam ao ciclo, e um erro no Loop encerra o flow de fila sem tirar o paciente da fila.

## O que mudaria a decisão

Se a Ares precisasse mostrar tempo estimado de espera calculado pelo histórico, ou mudar o texto por fila e por idioma, uma Lambda passaria a se justificar e faria também a formatação da posição. Se o SLA de chat aumentar, o número de voltas aumenta junto.

## Validação

Em 27/11/2026, com o Wait temporariamente em 20 segundos e a agente offline, o paciente 1001 recebeu as atualizações no chat. O primeiro teste mostrou o número cru ("posição 1.0"), o que levou às mensagens por faixa. No segundo teste, a mensagem "Você é o próximo da fila!" apareceu sem o decimal, a agente recebeu o chat depois das atualizações (o paciente não perdeu o lugar) e a pesquisa CSAT disparou no encerramento. Uma mensagem do paciente durante a espera não interrompeu o ciclo. O Wait foi devolvido a 2 minutos antes da publicação final.

Classificação: posição 1 🟢 implementado e validado; mensagens das posições 2, 3 e 4 ou mais 🟢 implementadas, com teste pendente por exigirem mais de um paciente na fila ao mesmo tempo.
