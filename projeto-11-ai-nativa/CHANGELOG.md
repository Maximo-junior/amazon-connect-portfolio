# Changelog · Projeto 11

## p11-v1.0 · dezembro de 2026

Adicionado: recepcionista de IA no agentic CX designer (aplicação AR_ACX_Recepcao, v0.1.14), com fluxos de recepção, segurança, pesquisa e fallback; checagem de emergência da mensagem inicial no flow, antes da IA; guardrail de entrada gerado do registro de idiomas; registro único de idiomas (português e inglês) com textos fixos traduzidos; ficha da atendente AR_VW_Ficha_RecepcaoIA e fluxo de guia por Terraform; assistente da atendente AR_AIA_ApoioAtendente no AI agent designer; contact tags e checagem de horário no flow principal; bateria de 16 casos de integração.

Alterado: AR_CF_Queue_Chat com mensagem de fila sem nome; o resumo de emergência passou a ser texto fixo; o nome e o ID do paciente identificados pela IA passaram a ir para a ficha.

Corrigido: ideação indireta em saúde mental ("quero sumir", "acabar com tudo") passava sem orientação; agora recebe CVV 188 e SAMU 192 com prioridade.

Conhecido: a IA nem sempre pede o código do paciente; a pergunta da mensagem inicial não é respondida; fila e pesquisa só em português; widget, WhatsApp, espanhol, avaliação da IA e testes automatizados ficam para os próximos projetos.
