# Runbook P11: AI agent de apoio à atendente (AR_AIA_ApoioAtendente)

Status: 🟢 implementado no console em 04/12/2026, versão 1. Teste funcional no passo 13.
Feito à mão por decisão do P11 (ver P11_STATUS). Este runbook recria tudo do zero.

## Peças e ordem de criação

1. Domínio de AI agents `ares-saude-v2-ia` (console da AWS → instância → AI Agents → Add domain).
   Chave padrão da AWS, sem integração de conhecimento. Uma instância aceita um único domínio.
   O Connect adiciona a tag `AmazonConnectEnabled: True`: nunca remover.
2. AI prompt `AR_PRM_ApoioAtendente` (site do Connect → AI agent designer → AI prompts).
   Tipo Orchestration, copiado do AgentAssistanceOrchestration, modelo Claude Sonnet 5 (Cross-Region NA).
   Texto: `connect/ai/prompts/AR_PRM_ApoioAtendente.v1.yaml`. Publicar para criar a versão.
   Limite: a seção `system` aceita no máximo 100.000 caracteres (o de sistema já usa 97.691).
3. Security profile `AR_SP_AIA_ApoioAtendente` (Users → Security profiles), só:
   - Flow modules: AR_MOD_ConsultarPreparo e AR_MOD_ConsultarRecontato (Access)
   - Workspace Applications: Connect assistant (View), exigido pela ferramenta GenerateNotes
4. Security profile `AR_SP_Agente`: Duplicate do Agent padrão + Connect assistant (View)
   + os mesmos dois flow modules. Atribuído à ana.ribeiro.
   Regra: no apoio à atendente, a ferramenta só roda se o perfil do AI agent E o da atendente a liberarem.
5. AI agent `AR_AIA_ApoioAtendente` (AI agent designer → AI agents → Create AI Agent).
   - Tipo Orchestration, copiado do AgentAssistanceOrchestrator
   - Locale: Portuguese (Brazilian), sempre: o público é a atendente
   - Security profile: AR_SP_AIA_ApoioAtendente
   - Prompt: AR_PRM_ApoioAtendente versão 1
   - Tools: ConsultarPreparo (Flow Modules, v1), ConsultarRecontato (Flow Modules, v1), GenerateNotes
   - Removidas: Retrieve, SearchGuides, SearchViews, get_app_catalog, SearchUICatalog, ComposeUI
   - Publicar. Não marcar como padrão: o bloco Connect assistant do flow aponta para ele explicitamente.

## Instruções das ferramentas

ConsultarPreparo: Returns the human-approved preparation text for one exam. Use when the agent or the
patient asks how to prepare for an exam. Pass only an exam code listed in the input description. Relay
the returned text unchanged; if nothing is found, say there is no approved preparation on file.

ConsultarRecontato: Checks whether the patient on this contact talked to Ares in the last 48 hours, and
about what. Needs no input: the patient comes from the contact itself. Use early in the contact or when
the agent asks about recent history, so the agent does not make the patient repeat themselves.

## Conferência pela CLI

- Rascunho: ID + `:$SAVED`. Versão publicada: ID + `:<número>`.
- `aws qconnect get-ai-agent ... --ai-agent-id "<ID>:$SAVED"` → prompt `<id do prompt>:1`, locale `pt_BR`.
- Ao salvar texto em arquivo no Windows: `PYTHONUTF8=1 PYTHONIOENCODING=utf-8`.

## Destroy

Tirar o agente do flow → apagar AI agent → apagar prompt → voltar a ana.ribeiro para Agent
→ apagar os dois perfis → desassociar e apagar o domínio. Conferir o Cost Explorer por Projeto=P11.
