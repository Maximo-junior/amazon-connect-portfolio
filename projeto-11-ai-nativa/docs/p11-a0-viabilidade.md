# P11-A0 — Teste de viabilidade

Data: 01/12/2026. Etapa só de leitura: nenhum recurso foi criado.

## Objetivo

Confirmar, antes da arquitetura, o plano de preço da instância, o acesso às telas de IA nativa do Connect e as ferramentas locais para o Terraform.

## Resultados

A instância `ares-saude-v2` (us-east-1, ACTIVE) fica numa conta-membro da organização, e não na conta de gerenciamento. O alias diverge da convenção `ares-saude-dev`. Como o alias não pode ser renomeado e os recursos do P9 e do P10 estão nessa instância, ele foi mantido, e a decisão vai para um ADR.

O plano Connect Customer foi inferido por duas evidências: o atributo `MAX_PACKAGE = true`, retornado por `list-instance-attributes` (não documentado), e o acesso ao agentic CX designer, que a documentação lista como exclusivo do Connect Customer.

O agentic CX designer está disponível. O AI agent designer exige configurar um Connect assistant antes de criar agentes.

Atributos relevantes: Contact Lens, flow logs, analytics de bot, message streaming e multi-party chat estão ligados. As chamadas de entrada e saída estão desligadas, o que fica anotado para o projeto de voz.

Ferramentas locais: Terraform v1.17.2 e AWS CLI 2.35.12. A autenticação usa `aws login` com o perfil `ares-dev`, via IAM Identity Center, com credenciais temporárias e nenhuma access key guardada na máquina.

## Lição registrada

Na primeira tentativa, o perfil `ares-dev` ficou apontando para a conta de gerenciamento da organização. O erro foi detectado com `list-instances`, que voltou vazio, e corrigido com um novo `aws login` escolhendo a conta certa. Desde então, todo comando usa `--profile ares-dev`.

## Status

🟢 Concluída. Nenhum custo gerado.
