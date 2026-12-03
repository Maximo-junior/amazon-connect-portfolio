"""AR_LF_Preparo_Consultar: devolve o texto de preparo aprovado de um exame.

O agente envia um codigo (ex.: GLICEMIA_JEJUM), nunca o nome em texto livre.
A propria tabela AR_TB_PreparoExames e a lista fechada: codigo fora dela
devolve NAO_ENCONTRADO e o agente oferece um atendente em vez de improvisar.

Multilingue (ADR-P11-03): cada item guarda o mapa `textos`, com uma entrada
por idioma do registro config/idiomas. A Lambda le o idioma do contato e busca
so aquela entrada. Se o exame nao tem texto aprovado nesse idioma, a resposta
e NAO_ENCONTRADO: texto clinico nunca e traduzido na hora nem entregue em
outro idioma. Idioma vazio ou mal formado cai no idioma padrao.

A projecao inclui exame_codigo de proposito: quando o item existe mas nao tem
o idioma pedido, o DynamoDB nao devolve Item so com textos.<idioma> (verificado
em 03/12/2026). Com a chave na projecao, o log separa "exame fora da lista" de
"sem texto no idioma".
"""
import json
import os
import re

TABELA = os.environ.get("TABELA_PREPARO", "AR_TB_PreparoExames")
IDIOMA_PADRAO = os.environ.get("IDIOMA_PADRAO", "pt_BR")

_CODIGO_VALIDO = re.compile(r"^[A-Z0-9_]{2,40}$")
_IDIOMA_VALIDO = re.compile(r"^[a-z]{2}_[A-Z]{2}$")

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


def _resposta(status, idioma, nome="", texto="", versao=""):
    return {"status": status, "nomeExame": nome, "textoPreparo": texto,
            "versao": versao, "idioma": idioma}


def normalizar_codigo(valor):
    return re.sub(r"[\s-]+", "_", str(valor or "").strip()).upper()


def resolver_idioma(detalhes):
    """Atributo do contato tem prioridade sobre o parametro do bloco."""
    atributos = (detalhes.get("ContactData") or {}).get("Attributes") or {}
    parametros = detalhes.get("Parameters") or {}
    bruto = str(atributos.get("idioma") or parametros.get("idioma") or "").strip()
    if "_" in bruto:
        lingua, regiao = bruto.split("_", 1)
        bruto = f"{lingua.lower()}_{regiao.upper()}"
    return bruto if _IDIOMA_VALIDO.match(bruto) else IDIOMA_PADRAO


def _log(contact_id, status, idioma, exame="", versao="", motivo=""):
    print(json.dumps({"evento": "preparo_consultado", "contact_id": contact_id,
                      "status": status, "idioma": idioma, "exame": exame,
                      "versao": versao, "motivo_log": motivo}))


def lambda_handler(event, context):
    detalhes = (event or {}).get("Details", {}) or {}
    contact_id = (detalhes.get("ContactData") or {}).get("ContactId", "")
    codigo = normalizar_codigo((detalhes.get("Parameters") or {}).get("exameCodigo"))
    idioma = resolver_idioma(detalhes)

    if not _CODIGO_VALIDO.match(codigo):
        _log(contact_id, "NAO_ENCONTRADO", idioma, motivo="codigo_invalido")
        return _resposta("NAO_ENCONTRADO", idioma)

    try:
        resultado = _dynamodb.get_item(
            TableName=TABELA,
            Key={"exame_codigo": {"S": codigo}},
            ProjectionExpression="exame_codigo, textos.#idi",
            ExpressionAttributeNames={"#idi": idioma},
        )
    except Exception as erro:  # falha segura: o agente oferece atendente
        print(json.dumps({"evento": "preparo_consultar_erro", "contact_id": contact_id,
                          "idioma": idioma, "tipo_erro": type(erro).__name__}))
        return _resposta("ERRO", idioma)

    item = resultado.get("Item")
    if not item:
        _log(contact_id, "NAO_ENCONTRADO", idioma, motivo="exame_fora_da_lista")
        return _resposta("NAO_ENCONTRADO", idioma)

    entrada = ((item.get("textos") or {}).get("M") or {}).get(idioma, {}).get("M") or {}
    texto = entrada.get("texto_preparo", {}).get("S", "")
    if not texto:
        _log(contact_id, "NAO_ENCONTRADO", idioma, exame=codigo, motivo="sem_texto_no_idioma")
        return _resposta("NAO_ENCONTRADO", idioma)

    versao = str(entrada.get("versao", {}).get("N", ""))
    _log(contact_id, "ENCONTRADO", idioma, exame=codigo, versao=versao)
    return _resposta("ENCONTRADO", idioma, entrada.get("nome_exame", {}).get("S", ""),
                     texto, versao)
