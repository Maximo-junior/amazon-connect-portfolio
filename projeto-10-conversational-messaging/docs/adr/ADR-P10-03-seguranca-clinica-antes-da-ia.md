# ADR P10-03: Regra de segurança clínica determinística antes da IA

Status: aceito em 28/11/2026.

## Contexto

O chat da Ares recebe pedidos em texto livre. Antes desta decisão, uma mensagem como "estou com dor no peito" seguia para a fila como qualquer pedido e, fora do horário, recebia apenas o aviso de atendimento fechado. A versão anterior da Lambda de classificação já tinha uma lista de sinais, mas comparava texto exato e misturava emergências com pedidos de remédio, o que gerava alerta de SAMU para perguntas comuns.

## Problema

Como garantir que um paciente em possível emergência seja orientado na hora, mesmo se o modelo de IA estiver fora do ar, lento ou errar, sem encher o atendimento de alarmes falsos?

## Opções

A primeira opção era confiar só na IA para reconhecer emergências. Ela entende frases que nenhuma lista prevê, mas a regra mais crítica do sistema passaria a depender de um serviço externo, de quota e de latência.

A segunda era usar só uma lista de termos. É previsível, barata e testável, mas não reconhece emergências descritas com outras palavras.

A terceira era combinar as duas: a lista roda primeiro, sobre o texto normalizado, e a IA entra como segunda camada para o que a lista não cobre.

Para a ação depois do alerta havia duas saídas: encerrar o chat após a orientação ou orientar e transferir para a fila Prioritário.

## Decisão

A Lambda `AR_LF_Recepcao_Classificar` normaliza o texto (minúsculas, sem acento, espaços únicos) e aplica três regras determinísticas antes de chamar o Bedrock: saúde mental (SAMU 192 e CVV 188), emergência médica (SAMU 192) e pedido clínico (equipe, sem alarme). Se nenhuma regra bate, o modelo classifica e pode marcar `emergencia=true`. Se o modelo falha, o fallback por palavras-chave classifica o motivo.

No flow, emergência recebe a orientação na hora e depois vai para a fila Prioritário com urgência ALTA. O caso fica registrado em contact tag e atributos.

## Justificativa

A regra crítica não depende do modelo. Termos parciais como `desmai` e `convuls` cobrem variações e erros de digitação. Separar o pedido clínico evita alarme falso. Transferir depois da orientação protege contra falsos positivos, como quem relata uma dor antiga e quer marcar consulta.

## Consequências

A lista precisa de manutenção e de um conjunto de teste para medir detecção e falsos positivos. A segunda camada depende da quota do Bedrock, que hoje está zerada na conta; enquanto isso, só a lista e o fallback atuam. O log registra apenas a regra acionada, nunca o texto do paciente.

## O que mudaria a decisão

Com a IA liberada e um conjunto de teste mostrando que ela detecta emergências com recall alto, a lista continuaria como primeira camada, mas poderia ficar mais curta e conservadora. Num atendimento por voz, a orientação seria falada e a transferência para um humano, imediata.
