# Mensagens interativas (ListPicker) · pausado

Status: 🟡 investigado e pausado. Retomado no Projeto 12.

## Objetivo

Mostrar um menu clicável no passo "Como posso ajudar?", com quatro opções (agendar consulta ou exame, resultado de exames, financeiro e convênios, falar com um atendente), mantendo a possibilidade de o paciente escrever livremente.

## O que foi feito

A Lambda do bot passou a responder a um texto interno `menu_ares` com `dialogAction` do tipo `ElicitIntent` e a mensagem ListPicker em `CustomPayload`. O flow enviava `menu_ares` ao bot pelo campo Initialize bot with message do Get customer input.

## Resultado

Em teste direto no Lex, pelo CloudShell, o menu voltou correto e o clique simulado em "Resultado de exames" fechou a intenção. No chat, o Get customer input terminou com `Results: Error` e `DependencyFailedException: Unable to write to callback destination`: o Lex gerou a resposta, mas o Connect não a entregou.

## Hipóteses descartadas

Em um flow separado, `AR_CF_Chat_TesteMenu`, três testes isolaram a causa: o menu da Ares pela mensagem de inicialização falhou; um menu idêntico ao exemplo da documentação da AWS também falhou, o que descartou o conteúdo; o paciente digitando `menu_ares` também falhou, o que descartou a mensagem de inicialização.

## Hipóteses abertas

O tipo de resposta `ElicitIntent`, já que exemplos que funcionam usam `ElicitSlot`, e o widget do Test chat não aceitar mensagens interativas (menos provável, porque o guia da AWS usa o próprio Test chat).

## Próximo passo

No P12, o bot de agendamento terá slots e precisa mostrar horários como lista, o que permite testar `ElicitSlot` sem mexer no bot de recepção. O flow principal está sem menu e validado.
