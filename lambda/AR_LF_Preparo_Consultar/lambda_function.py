"""AR_LF_Preparo_Consultar: devolve o texto de preparo aprovado de um exame.

O agente envia um codigo (ex.: GLICEMIA_JEJUM), nunca o nome em texto livre.
A propria tabela AR_TB_PreparoExames e a lista fechada: codigo fora dela
devolve NAO_ENCONTRADO e o agente oferece um atendente em vez de improvisar.
O texto e repassado sem reescrita, e a versao permite rastrear o que foi dito.
"""
import json
import os
import re

TABELA = os.environ.get("TABELA_PREPARO", "AR_TB_PreparoExames")

_CODIGO_VALIDO = re.compile(r"^[A-Z0-9_]{2,40}$")

try:
    import boto3
    from botocore.config import Config

    _dynamodb = boto3.client(
        "dynamodb",
        config=Config(connect_timeout=0.5, read_timeout=1,
                      retries={"mode": "standard", "total_max_attempts": 1}),
    )
except ImportError:  # testes locais sem boto3
    _dynamodb = None


def _resposta(status, nome="", texto="", versao=""):
    return {"status": status, "nomeExame": nome, "textoPreparo": texto, "versao": versao}


def normalizar_codigo(valor):
    return re.sub(r"[\s-]+", "_", str(valor or "").strip()).upper()


def lambda_handler(event, context):
    detalhes = (event or {}).get("Details", {}) or {}
    contact_id = (detalhes.get("ContactData") or {}).get("ContactId", "")
    codigo = normalizar_codigo((detalhes.get("Parameters") or {}).get("exameCodigo"))

    if not _CODIGO_VALIDO.match(codigo):
        print(json.dumps({"evento": "preparo_consultado", "contact_id": contact_id,
                          "status": "NAO_ENCONTRADO", "motivo_log": "codigo_invalido"}))
        return _resposta("NAO_ENCONTRADO")

    try:
        resultado = _dynamodb.get_item(
            TableName=TABELA,
            Key={"exame_codigo": {"S": codigo}},
            ProjectionExpression="nome_exame, texto_preparo, versao",
        )
    except Exception as erro:  # falha segura: o agente oferece atendente
        print(json.dumps({"evento": "preparo_consultar_erro", "contact_id": contact_id,
                          "tipo_erro": type(erro).__name__}))
        return _resposta("ERRO")

    item = resultado.get("Item")
    texto = (item or {}).get("texto_preparo", {}).get("S", "")
    if not item or not texto:
        resposta = _resposta("NAO_ENCONTRADO")
    else:
        resposta = _resposta(
            "ENCONTRADO",
            item.get("nome_exame", {}).get("S", ""),
            texto,
            str(item.get("versao", {}).get("N", "")),
        )

    print(json.dumps({"evento": "preparo_consultado", "contact_id": contact_id,
                      "exame": codigo if resposta["status"] == "ENCONTRADO" else "",
                      "versao": resposta["versao"], "status": resposta["status"]}))
    return resposta
