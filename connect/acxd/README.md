# Agentic CX designer (P11): Recepcionista AR_ACX_Recepcao

Exports do workspace `ares-saude-v2-acxd` (us-east-1). Não há Terraform nem CloudFormation
para o designer; estes arquivos são a fonte versionada e a recriação é por Import no console
(automação pelo ACXD SDK fica para o P25).

## Conteúdo

| Pasta | Arquivo | Origem |
|---|---|---|
| `guardrails/` | `AR_GR_EmergenciaEntrada.guardrail.json` | **Gerado** por `scripts/gerar_termos_guardrail.py` a partir de `config/idiomas`. Não editar à mão. |
| `flows/` | `ARFLRecepcao`, `ARFLSeguranca`, `ARFLPesquisa`, `ARFLFallback` (`.flow.json`) | Export do designer (fluxo → Settings → Advanced → Export) |
| `slots/` | `motivoAtendimento`, `notaAtendimento` (`.slot-values.json`) | Download dos valores do slot |

Nomes de fluxo só aceitam letras e números (`ARFL` + PascalCase); o Resource ID é igual ao nome
e é por ele que o guardrail aponta (`"flowId": "ARFLSeguranca"`).

## Ordem de recriação

1. Context variables: `idioma`, `pacienteId`, `primeiroNome`, `canal` (Allow frontend updates ligado);
   `motivoContato`, `resumoIA`, `emergencia` (desligado). Todas String.
2. Data requests (Connect flow module, **Latest**): ConsultarPreparo, ConsultarRecontato,
   IdentificarPaciente, VerificarEmergencia, DetectarIdioma, RegistrarPesquisa.
3. Slots: criar `motivoAtendimento` e `notaAtendimento` e importar os valores
   (motivo com Skip translation em todos os valores).
4. Fluxos: ARFLPesquisa, ARFLFallback, ARFLRecepcao e por último ARFLSeguranca.
   O Redirect do ARFLSeguranca aponta para o **ID do nó** Generative Journey do ARFLRecepcao:
   se o nó for recriado, o ID muda e o Redirect precisa ser atualizado.
5. Guardrail: Import → Replace com o JSON gerado → Save.
6. Aplicação `AR_ACX_Recepcao`: anexar os 4 fluxos; Welcome = ARFLRecepcao;
   Fallback/Unknown/Incomprehension = ARFLFallback; anexar o guardrail (Input).
7. Deploy → Development → Build (sem deploy até existir o contact flow do passo 13).

## Segurança

Antes de cada commit: varredura por ARN, URL de instância, account ID, segredo, telefone e CPF.
Todos os dados de paciente nos fluxos e mocks são fictícios.
