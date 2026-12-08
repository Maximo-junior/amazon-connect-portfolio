# Traduções da aplicação AR_ACX_Recepcao (agentic CX designer)

`ARES_traducoes.template.csv` guarda os textos fixos da aplicação em pt-BR e en-US
(perguntas e agradecimento da pesquisa, mensagens de transferência, fallback e o
texto de falha da Segurança). Os valores dos slots e a variável
`{VerificarEmergencia.mensagemOrientacao}` ficam iguais nos dois idiomas de propósito:
os slots são valores canônicos usados no roteamento, e a orientação de emergência já
vem no idioma certo da Lambda `AR_LF_Emergencia_Verificar`.

O ID do workspace foi trocado por `<ACXD_WORKSPACE_ID>`. Os demais UUIDs são IDs de
nós dos fluxos, os mesmos que aparecem nos fluxos exportados em `../flows/`.

## Como aplicar

1. No designer, Translations → Download (Slots e Flow messages, os dois idiomas) → Prepare download.
2. Preencher a coluna en-US. Trocar `<ACXD_WORKSPACE_ID>` pelo ID real só no arquivo local, nunca no repositório.
3. Subir só as colunas que mudaram (key + en-US), para não tocar no pt-BR.
4. Upload → All uploads → conferir a prévia (linhas, idiomas) → **Apply**. O upload sozinho não grava nada.
5. Baixar de novo e comparar por script: pt-BR igual ao anterior, en-US igual ao enviado.
6. Build e deploy. A tradução só vale no Connect depois do deploy, com os dois idiomas marcados em Deployment languages.

## Como o idioma é escolhido

O texto fixo sai no idioma da sessão, que vem do atributo de sistema **Language** do
contato no momento em que ele entra no bloco Agentic CX (Set contact attributes →
System → Language = `en-US`). O atributo `idioma` (context variable) é outra coisa:
ele chega ao prompt da Recepcionista e não troca os textos fixos.
