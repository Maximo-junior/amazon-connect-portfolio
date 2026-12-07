# ADR-P11-02 — Terraform em três camadas e estado remoto com lock nativo do S3

Status: aceito; nota de execução em 07/12/2026 no fim do documento
Data: 01/12/2026

## Contexto

O Terraform foi escolhido para o portfólio, mas a base prevista no P9 ainda não foi construída: estado remoto, estrutura de pastas e pipeline. Os recursos do P9 e do P10 (tabelas, Lambdas, flows e filas) foram criados no console, e a instância ares-saude-v2 também já existe. No P11 entram recursos com níveis diferentes de suporte em IaC: Lambda, DynamoDB e flow modules têm recursos no provider `aws`; o Connect assistant e os AI agents existem no CloudFormation; e a aplicação do agentic CX designer não tem suporte de IaC documentado.

## Problema

Precisamos definir o que vai para o Terraform, como lidar com o que já existe e onde guardar o estado com segurança.

## Opções avaliadas

**Tudo no console, documentado.** É rápido, mas não mostra IaC, que é requisito do portfólio, e não permite destruir o ambiente com um comando.

**Tudo no Terraform, inclusive o que não é suportado.** Força o uso de recursos genéricos ou de chamadas de API dentro do Terraform. Isso aumenta a complexidade e a fragilidade só para cobrir a aplicação do designer.

**Três camadas, com a fronteira documentada.** O que o provider cobre bem fica no Terraform; o que só existe no CloudFormation entra pelo provider `awscc`, se a cobertura for confirmada; e o que não tem IaC fica no console, com o motivo registrado.

## Decisão

Três camadas.

| Camada | O que entra | Ferramenta |
|---|---|---|
| 1. Terraform com o provider `aws` | bucket do estado (bootstrap), tabelas DynamoDB (as duas novas e as duas importadas), Lambdas e roles IAM, log groups com retenção, flow modules das ferramentas, itens da AR_TB_PreparoExames | Terraform |
| 2. Terraform com o provider `awscc`, se a cobertura for confirmada | Connect assistant e AI agent de apoio | Terraform, ou console como alternativa |
| 3. Console, documentado | aplicação AR_ACX_Recepcao no agentic CX designer | console, com export para o repositório se houver |

O estado fica num backend S3 com criptografia e com o lock nativo do S3 (`use_lockfile = true`). O bucket de estado é criado por uma configuração separada de bootstrap, com estado local, porque não dá para guardar o estado de um bucket dentro dele mesmo antes que ele exista.

Os recursos que já existem entram por blocos `import`, sem ser recriados. A primeira importação é a das tabelas AR_TB_Pacientes e AR_TB_Pesquisas.

O alias da instância (`ares-saude-v2`) e os IDs que vêm de fora do Terraform ficam em variáveis. Nenhum ID ou ARN fica fixo no código.

Toda execução usa `AWS_PROFILE=ares-dev`.

## Justificativa

O lock nativo do S3 dispensa uma tabela DynamoDB só para locks. A documentação da HashiCorp diz que o S3 backend suporta lock com `use_lockfile` e que o lock por DynamoDB está obsoleto e será removido numa versão futura. Começar com o mecanismo obsoleto seria criar dívida técnica no primeiro dia.

Importar em vez de recriar preserva os dados e as evidências do P10. É também o cenário mais comum em empresa: quase ninguém começa o IaC do zero, e a maioria herda recursos feitos à mão.

Documentar a fronteira do IaC, em vez de forçar o Terraform onde não há suporte, é mais honesto e mais fácil de manter.

## Consequências

O pipeline com GitHub Actions e OIDC fica para uma etapa própria, depois que o fluxo local de plan e apply estiver estável. Ele não bloqueia o P11. A camada 3 obriga a refazer a aplicação do designer à mão se o ambiente for recriado; isso fica num runbook. O `.tfstate` nunca vai para o Git, e o `.gitignore` cobre `*.tfstate`, `*.tfstate.*`, `.terraform/` e `*.tfplan`. O estado pode conter dados sensíveis dos recursos, por isso o bucket é privado, criptografado e tem o versionamento ativado.

## O que mudaria esta decisão

Se o agentic CX designer ganhar suporte em CloudFormation ou em API de exportação e importação, a camada 3 sobe para a camada 2. Se a equipe crescesse, o estado seria separado por domínio (dados, Connect, IA), para reduzir o impacto de cada apply, e o apply passaria a rodar só pelo pipeline, com aprovação.

## Verificações antes da execução

1. O `terraform init` com o perfil do `aws login` precisa funcionar direto. Se não funcionar, usar `credential_process` com `aws configure export-credentials`.
2. Confirmar se o provider `awscc` cobre `AWS::Wisdom::Assistant` e `AWS::Wisdom::AIAgent`. Esses tipos estão documentados no CloudFormation.
3. Conferir o esquema real das tabelas existentes com `describe-table` antes do import.
4. Habilitar a invocação externa dos flow modules. A API (`ExternalInvocationConfiguration.Enabled` no `CreateContactFlowModule`) e o CloudFormation (`AWS::Connect::ContactFlowModule`) já suportam isso. Falta confirmar se o recurso `aws_connect_contact_flow_module` do provider `aws` expõe esse campo. Se não expuser, o módulo vai para o provider `awscc`, que é gerado a partir do CloudFormation e tende a ter o campo.

## Nota de execução (07/12/2026)

A verificação 4 confirmou a hipótese: o provider `aws` 6.74 não expõe invocação externa, schema nem versões de módulo, e os flow modules das ferramentas foram para o `awscc` 1.111.0, com o módulo reutilizável `infra/modules/connect-tool-module`. O domínio de AI agents, o AI prompt, os perfis e o AI agent de apoio ficaram no console, por decisão de 02/12, com o prompt versionado em `connect/ai/prompts/` e um runbook; o `awscc` tem os tipos `AWS::Wisdom::*`, mas a forma como as ferramentas do agente aparecem no schema não foi verificada. A aplicação do designer ficou na camada 3, como previsto, com os flows exportados em JSON e as traduções em CSV em `connect/acxd/`. O `AR_MOD_DetectarIdioma` e o contact flow principal ainda estão fora do Terraform (o fluxo é versionado como template sanitizado).

## Fontes

- Backend S3 do Terraform: https://developer.hashicorp.com/terraform/language/backend/s3
- AWS::Wisdom::AIAgent: https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-resource-wisdom-aiagent.html
- Recurso aws_bedrockagentcore_gateway no provider: avaliado e deixado para o P17
