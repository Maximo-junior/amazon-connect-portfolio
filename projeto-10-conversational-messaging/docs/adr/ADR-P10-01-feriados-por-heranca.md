# ADR P10-01: Feriados centralizados em um horário pai com herança

Status: aceito em 27/11/2026.

## Contexto

O fluxo principal de chat da Ares (Ares_Fluxo_Recepcao_Digital-_v2) passou a verificar o horário da fila com o bloco Check hours of operation antes de transferir o paciente. Fora do horário, o paciente recebe um aviso com o horário de funcionamento e a orientação de ligar para o SAMU 192 em caso de emergência. Faltava fechar o atendimento humano nos feriados. Hoje existe um único horário, o Ares_Horario_Comercial, mas a trilha prevê mais filas e unidades com horários diferentes, e cada uma precisaria dos mesmos feriados.

## Problema

Cadastrar os feriados dentro de cada horário obriga a repetir o cadastro a cada novo horário e a lembrar de atualizar todos quando a lista mudar. Um horário esquecido abre a fila num feriado, e a falha só aparece quando um paciente fica esperando sem atendente.

## Opções

A primeira opção era cadastrar os feriados direto no Ares_Horario_Comercial. É a mais simples hoje, mas não escala: cada novo horário recebe um recadastro.

A segunda era copiar as exceções de um horário para outro com a opção Copy from another Hours of Operation. Isso evita a digitação, mas as cópias ficam independentes da origem, então uma mudança na lista não chega aos horários já copiados.

A terceira era criar um horário pai só com os feriados e ligar os demais a ele no modo Inherit. Segundo a documentação da AWS, o filho herda as exceções do pai e recebe automaticamente as mudanças feitas nele.

## Decisão

Foi criado o horário AR_HO_Feriados_Nacionais, com fuso America/Sao_Paulo igual ao do comercial, contendo as exceções recorrentes Feriado_Natal (25/12) e Feriado_AnoNovo (01/01), ambas do tipo Closed, anuais, fechadas o dia todo e com vigência de 27/11/2026 a 31/12/2030. O Ares_Horario_Comercial foi ligado a ele no modo Inherit, e as duas exceções aparecem no comercial com a indicação Inherited from AR_HO_Feriados_Nacionais. O calendário de exceções do comercial mostra 25/12/2026 e 01/01/2027 fechados.

## Justificativa

A lista de feriados passa a ter uma única fonte. Um novo horário de fila só precisa de uma ligação para receber o calendário inteiro. Pela documentação, cada horário aceita até 50 exceções, as exceções herdadas não entram nessa conta e um filho pode herdar de até três pais, o que permite separar depois feriados nacionais de feriados municipais de cada unidade.

## Consequências e limitações

Somente exceções recorrentes são herdadas; exceções do tipo temporary hours ficam no horário onde foram criadas, como a própria tela de Linked hours of operations informa. Por isso todo feriado do pai precisa ser um recurring event.

O horário semanal do pai (todo dia, 9h às 17h, valor padrão da tela) não afeta os filhos, porque a herança vale para as exceções. Ele foi mantido apenas porque a tela exige um horário.

A vigência termina em 31/12/2030. Depois dessa data as regras deixam de valer e precisam ser estendidas, o que deve entrar no runbook de operação.

O calendário exibe o fechamento como 12:01 AM a 11:59 PM. Na Ares isso não tem efeito, porque o horário comercial começa às 7h, mas um horário 24 horas teria um minuto aberto no início do feriado, o que deve ser conferido se a Ares tiver plantão.

Apenas Natal e Ano-Novo foram cadastrados, porque o objetivo do portfólio é demonstrar o mecanismo. Os demais feriados nacionais de data fixa seguiriam o mesmo padrão. Os feriados que dependem da Páscoa (Sexta-feira Santa) e os pontos facultativos (Carnaval e Corpus Christi) mudam de data a cada ano e não cabem numa recorrência anual. Em produção, eles seriam cadastrados ano a ano, de preferência por um job agendado (EventBridge Scheduler com Lambda chamando a API de exceções) a partir da portaria federal publicada no fim de cada ano. Esse job fica como 🔵 conceitual.

## Validação

O caminho fechado do fluxo foi validado em 27/11/2026 com uma exceção temporária de fechamento criada diretamente no Ares_Horario_Comercial e apagada logo após o teste. A herança foi validada na configuração e no calendário. Falta validar no fluxo que o Check hours of operation respeita uma exceção herdada, repetindo o teste com a exceção temporária criada no AR_HO_Feriados_Nacionais. Esse teste continua pendente.

Classificação: mensagem fora do horário 🟢 implementado e validado; feriados com herança 🟢 implementado, com a validação no fluxo pendente; feriados móveis 🔵 conceitual.
