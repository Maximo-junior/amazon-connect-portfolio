# Troubleshooting

Problemas reais encontrados no projeto, no formato sintoma, hipóteses, evidência, diagnóstico, correção e prevenção.

## 1. Erro 400 genérico ao criar métrica com tags

**Sintoma:** ao salvar a primeira métrica de SLA, o console mostrou apenas "400: Invalid request. Please verify your request format.". O console do navegador mostrou a chamada para `metrics/definitions` com 400, também sem motivo.

**Hipóteses:** caracteres especiais na descrição, formato do nome e, por último, as tags.

**Isolamento:** sem as tags, a métrica foi salva.

**Evidência:** no CloudTrail (Event history, evento `CreateMetric` de `connect.amazonaws.com`), a chamada falha tinha `errorCode: ValidationException` e a mensagem de que as chaves das tags não atendiam ao padrão `(?!aws:)[a-zA-Z+-=._:/]+`. Em `requestParameters`, três chaves tinham um espaço no final: `"Project "`, `"Env "`, `"Owner "`. O espaço não aparecia na tela.

**Diagnóstico:** espaço invisível no fim das chaves, sobra de uma digitação em que chave e valor foram escritos juntos. Há também uma divergência: o padrão publicado na referência da API `CreateMetric` aceita espaços, mas o serviço não.

**Correção:** salvar sem tags e aplicar as tags depois pela edição, com as chaves digitadas do zero.

**Prevenção:** no Terraform, as tags virão de `default_tags`, escritas uma vez. Lição geral: quando o console devolve erro genérico, o CloudTrail costuma ter a mensagem completa, inclusive de chamadas que falharam.

## 2. Posição na fila aparecendo como "1.0"

**Sintoma:** a mensagem mostrava "Sua posição na fila é 1.0".

**Diagnóstico:** a métrica de posição do Get metrics chega como número decimal, e o flow não formata números.

**Correção:** trocar o número por frases prontas escolhidas por faixa num Check contact attributes (≤ 1, ≤ 2, ≤ 3, senão "continua na fila"). Detalhes no [ADR P10-02](adr/ADR-P10-02-posicao-na-fila.md).

## 3. Nome do Loop rejeitado

**Sintoma:** o bloco Loop não aceitou o nome `Atualizacoes_Fila`.

**Diagnóstico:** o nome do loop aceita só letras e números.

**Correção:** `AtualizacoesFila`.

## 4. Mensagem de transferência antes do aviso de fechado

**Sintoma:** fora do horário, o bot dizia "Vou encaminhar você para nossa equipe" e logo depois que o atendimento estava fechado.

**Diagnóstico:** a mensagem de encaminhamento vinha antes do Check hours of operation.

**Correção:** nova ordem: Set working queue, Check hours of operation e só então a mensagem, que agora só aparece com a fila aberta.

## 5. Fila Prioritário aparecendo fechada

**Sintoma:** no teste de emergência, a fila Prioritário estava fechada num momento em que as outras estavam abertas.

**Evidência:** a fila estava ligada a outro horário, e não ao `Ares_Horario_Comercial`, que tinha a exceção de abertura do teste.

**Correção:** ligar a fila ao `Ares_Horario_Comercial`, que também herda os feriados do horário pai. O teste errado acabou validando o caminho de emergência fora do horário.

## 6. Erro da Lambda de classificação desconectava o paciente

**Sintoma:** revisando o JSON exportado, a saída de erro do bloco que chama `AR_LF_Recepcao_Classificar` ia direto para Disconnect, sem mensagem.

**Correção:** o erro agora grava atributos de segurança (`origem_alerta = ERRO_CLASSIFICACAO`), envia uma mensagem com a orientação do SAMU e transfere para a fila Prioritário.

**Prevenção:** revisar no JSON, não só no editor, para onde vai cada saída de erro.

## 7. ThrottlingException em todas as chamadas ao Bedrock

**Sintoma:** a classificação por IA nunca respondia, e o fallback assumia sempre.

**Evidência:** `ThrottlingException` nos logs da Lambda. No Service Quotas, quota aplicada de 0 tokens por minuto para o Nova Micro e para os demais modelos.

**Diagnóstico:** quotas padrão não provisionadas, um problema conhecido de contas novas.

**Correção:** depende de um caso no Suporte da AWS, ainda não aberto. Enquanto isso, a regra de segurança e o fallback garantem o atendimento.

**Consequência registrada:** a classificação vista no P9 e no P10 sempre veio do fallback, e não da IA.

## 8. Avg. agent greeting time sempre vazio

**Sintoma:** o cartão do painel nunca mostrava valor, mesmo com a agente respondendo.

**Diagnóstico:** pela documentação de métricas, ele só existe para contatos analisados pelo conversational analytics, que não está ligado.

**Correção:** trocar pelo Avg. agent first response time, calculado a partir do próprio chat.
