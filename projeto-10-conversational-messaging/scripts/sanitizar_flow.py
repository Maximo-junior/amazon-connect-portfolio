"""Sanitiza um JSON exportado do Amazon Connect antes de ir para o GitHub.

Troca account ID, IDs de instância, filas, flows, bots e aliases dentro dos ARNs por marcadores.\nOs identificadores dos blocos (UUIDs soltos) são mantidos, porque o flow depende deles.
Uso: python sanitizar_flow.py entrada.json saida.json
Depois rode scripts/verificar_segredos.sh na pasta antes do commit.
"""
import re
import sys

UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"

REGRAS = [
    # arn do Connect: instância + recurso
    (re.compile(rf"arn:aws:connect:[a-z0-9-]+:\d{{12}}:instance/{UUID}/([a-z-]+)/{UUID}"),
     lambda m: f"arn:aws:connect:<REGIAO>:<ACCOUNT_ID>:instance/<INSTANCE_ID>/{m.group(1)}/<{m.group(1).upper().replace('-', '_')}_ID>"),
    (re.compile(rf"arn:aws:connect:[a-z0-9-]+:\d{{12}}:instance/{UUID}"),
     lambda m: "arn:aws:connect:<REGIAO>:<ACCOUNT_ID>:instance/<INSTANCE_ID>"),
    # Lambda: mantém o nome da função, que não é sensível
    (re.compile(r"arn:aws:lambda:[a-z0-9-]+:\d{12}:function:"),
     lambda m: "arn:aws:lambda:<REGIAO>:<ACCOUNT_ID>:function:"),
    # Lex V2: bot e alias
    (re.compile(r"arn:aws:lex:[a-z0-9-]+:\d{12}:bot-alias/[A-Z0-9]+/[A-Z0-9]+"),
     lambda m: "arn:aws:lex:<REGIAO>:<ACCOUNT_ID>:bot-alias/<BOT_ID>/<ALIAS_ID>"),
    # qualquer outro ARN com conta
    (re.compile(r"(arn:aws:[a-z0-9-]+:[a-z0-9-]*:)\d{12}"), lambda m: m.group(1) + "<ACCOUNT_ID>"),
    # sobras: account ID solto e UUIDs
    (re.compile(r"(?<!\d)\d{12}(?!\d)"), lambda m: "<ACCOUNT_ID>"),
]
# Os UUIDs fora de ARN são identificadores dos blocos do flow e precisam ficar,
# senão as ligações entre blocos quebram e o JSON não importa mais.


def sanitizar(texto: str) -> str:
    for padrao, troca in REGRAS:
        texto = padrao.sub(troca, texto)
    return texto


if __name__ == "__main__":
    origem, destino = sys.argv[1], sys.argv[2]
    with open(origem, encoding="utf-8") as f:
        conteudo = f.read()
    with open(destino, "w", encoding="utf-8") as f:
        f.write(sanitizar(conteudo))
    print(f"Sanitizado: {destino}")
