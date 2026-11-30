# Limitações e próximos passos

## Limitações conhecidas

**Bedrock com quota zero.** A classificação por IA generativa está no código e bloqueada pela quota da conta. Tudo o que aparece como classificação no chat e na ficha da agente vem do fallback por palavras-chave, inclusive o que foi mostrado no Projeto 9. A regra de segurança e o roteamento funcionam sem o modelo.

**Feriados móveis.** Sexta-feira Santa, Carnaval e Corpus Christi mudam de data todo ano e não cabem numa recorrência anual. Em produção, seriam cadastrados ano a ano por um job agendado (EventBridge Scheduler com Lambda chamando a API de exceções de horário). 🔵 Conceitual.

**Posições 2, 3 e 4+ na fila.** Implementadas, mas sem teste com vários pacientes na fila ao mesmo tempo. A primeira mensagem de posição às vezes sai pela saída genérica, provavelmente porque a métrica ainda está vazia nos primeiros segundos; o paciente recebe uma mensagem correta, só menos específica.

**Teste A/B da boas-vindas.** Ficou conceitual. O desenho seria um bloco Distribute by percentage antes da primeira pergunta, com a variante gravada em atributo e tag e a taxa de identificação como métrica de sucesso. Sem tráfego real, o laboratório não teria volume para comparar as versões com confiança.

**Menu interativo (ListPicker).** O Lex devolve o menu corretamente em teste direto, mas no chat o bloco Get customer input termina com `DependencyFailedException: Unable to write to callback destination`. Foi pausado e volta no P12 com `ElicitSlot` no bot de agendamento. Registro em [connect/interactive-templates](../connect/interactive-templates/README.md).

**Dashboard summary por IA.** Nunca exibiu conteúdo nesta instância; a documentação descreve o recurso como preview.

**ARNs de fila fixos no código.** A Lambda de classificação ainda tem os ARNs das filas no código (sanitizados neste repositório). Devem ir para variáveis de ambiente, preenchidas pelo Terraform.

**Nomes fora do padrão.** As filas ainda se chamam `Ares_Fila_*` em vez de `AR_Q_*`, o horário comercial `Ares_Horario_Comercial` em vez de `AR_HO_Comercial`, e as respostas rápidas não seguem `AR_QR_*`. Renomear não quebra os flows, que referenciam os recursos pelo ID.

## Destino das pendências

| Pendência | Projeto |
|---|---|
| IA nativa do Connect: agentic CX designer (autoatendimento) e AI agent designer (assistente da agente) | P11 |
| Tabulação no pós-atendimento, task de retorno e ciclo fechado da pesquisa | P11 |
| Recontato em 48 horas | P11 |
| Flow modules na reorganização do flow principal | P11 |
| Conjunto de teste de 30 mensagens (depende da IA) | P11 |
| ListPicker e mensagens interativas | P12 |
| Persistent chat e anexos | P13 |
| Transferências com quick connects | P19 |
| Matriz de permissões dos security profiles | P20 |
| Terraform dos flows e dos recursos do Connect | P9 (pendência) |
