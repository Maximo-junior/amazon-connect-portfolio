"""AR_LF_Paciente_IdentificarV2: identifica o paciente da conversa.

WhatsApp: usa o telefone do contato (contexto do Connect), transformado em
HMAC-SHA256, no GSI_TelefoneHmac. Um codigo digitado e ignorado nesse canal,
para que uma injecao de prompt nao faca o agente consultar outro paciente.
Chat web: usa o codigoPaciente informado (4 a 10 digitos).

Devolve so pacienteId e primeiro nome. Nunca registra telefone, nome ou HMAC.
"""
import hashlib
import hmac
import json
import os
import re

TABELA = os.environ.get("TABELA_PACIENTES", "AR_TB_Pacientes")
INDICE = os.environ.get("INDICE_TELEFONE", "GSI_TelefoneHmac")
PARAM_CHAVE = os.environ.get("PARAM_CHAVE_HMAC", "/ares/dev/pacientes/hmac-telefone")

_CODIGO_VALIDO = re.compile(r"^\d{4,10}$")

# Clientes criados na fase Init (fora do handler): essa fase tem limite
# proprio de 10 s e nao consome o timeout de 3 s da invocacao.
# Timeouts curtos e uma unica tentativa: o Connect espera no maximo 8 s,
# e preferimos devolver ERRO rapido (o agente escala) a estourar o tempo.
try:
    import boto3
    from botocore.config import Config

    _CONFIG = Config(connect_timeout=0.5, read_timeout=1,
                     retries={"mode": "standard", "total_max_attempts": 1})
    _dynamodb = boto3.client("dynamodb", config=_CONFIG)
    _ssm = boto3.client("ssm", config=_CONFIG)
except ImportError:  # testes locais sem boto3: os testes injetam clientes falsos
    _dynamodb = None
    _ssm = None

_chave_hmac = None  # lida do SSM na primeira busca por telefone e reaproveitada


def _cliente_dynamodb():
    return _dynamodb


def _obter_chave():
    global _chave_hmac
    if _chave_hmac is None:
        resposta = _ssm.get_parameter(Name=PARAM_CHAVE, WithDecryption=True)
        _chave_hmac = resposta["Parameter"]["Value"].encode("utf-8")
    return _chave_hmac


def normalizar_telefone(endereco):
    """'+55 (27) 99999-0000' -> '+5527999990000'. Devolve None se nao parecer E.164."""
    if not endereco:
        return None
    digitos = re.sub(r"\D", "", str(endereco))
    if not 8 <= len(digitos) <= 15:
        return None
    return "+" + digitos


def calcular_hmac(telefone_normalizado, chave):
    return hmac.new(chave, telefone_normalizado.encode("utf-8"), hashlib.sha256).hexdigest()


def primeiro_nome(nome_completo):
    partes = (nome_completo or "").split()
    return partes[0] if partes else ""


def _resposta(status, paciente_id="", nome=""):
    return {"status": status, "pacienteId": paciente_id, "primeiroNome": nome}


def _buscar_por_telefone(telefone):
    chave_hmac = calcular_hmac(telefone, _obter_chave())
    resultado = _cliente_dynamodb().query(
        TableName=TABELA,
        IndexName=INDICE,
        KeyConditionExpression="telefone_hmac = :h",
        ExpressionAttributeValues={":h": {"S": chave_hmac}},
        Limit=2,
    )
    itens = resultado.get("Items", [])
    if len(itens) != 1:
        # 0 = nao cadastrado; 2 = telefone compartilhado (ex.: familia).
        # Nos dois casos o agente pede o codigo ao paciente.
        return None, ("telefone_ambiguo" if len(itens) > 1 else "telefone_sem_cadastro")
    return itens[0], "telefone"


def _buscar_por_codigo(codigo):
    resultado = _cliente_dynamodb().get_item(
        TableName=TABELA,
        Key={"paciente_id": {"S": codigo}},
        ProjectionExpression="paciente_id, nome",
    )
    item = resultado.get("Item")
    return item, ("codigo" if item else "codigo_sem_cadastro")


def lambda_handler(event, context):
    dados = (event or {}).get("Details", {}).get("ContactData", {}) or {}
    parametros = (event or {}).get("Details", {}).get("Parameters", {}) or {}
    contact_id = dados.get("ContactId", "")
    endpoint = dados.get("CustomerEndpoint") or {}

    metodo = "nenhum"
    try:
        if endpoint.get("Type") == "TELEPHONE_NUMBER":
            telefone = normalizar_telefone(endpoint.get("Address"))
            if telefone is None:
                metodo = "telefone_invalido"
                item = None
            else:
                item, metodo = _buscar_por_telefone(telefone)
        else:
            codigo = str(parametros.get("codigoPaciente", "")).strip()
            if not _CODIGO_VALIDO.match(codigo):
                metodo = "codigo_invalido"
                item = None
            else:
                item, metodo = _buscar_por_codigo(codigo)

        if item is None:
            resposta = _resposta("NAO_ENCONTRADO")
        else:
            resposta = _resposta(
                "ENCONTRADO",
                item["paciente_id"]["S"],
                primeiro_nome(item.get("nome", {}).get("S", "")),
            )
    except Exception as erro:  # falha segura: o agente escala para humano
        print(json.dumps({"evento": "paciente_identificar_erro", "contact_id": contact_id,
                          "tipo_erro": type(erro).__name__}))
        return _resposta("ERRO")

    print(json.dumps({"evento": "paciente_identificado", "contact_id": contact_id,
                      "metodo": metodo, "status": resposta["status"]}))
    return resposta
