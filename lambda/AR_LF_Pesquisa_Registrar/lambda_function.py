"""AR_LF_Pesquisa_Registrar: grava CSAT (1 a 5) e NPS (0 a 10) em AR_TB_Pesquisas.

Atende dois clientes:
- P10: o flow AR_CF_Disconnect_Pesquisa_CSAT_NPS (le "status_pesquisa", valores antigos).
- P11: a ferramenta AR_MOD_RegistrarPesquisa (le "status": REGISTRADO, JA_REGISTRADO,
  INVALIDO, ERRO).

Escrita condicional: uma nota valida nunca e sobrescrita (idempotencia). Uma resposta
invalida pode ser substituida por uma valida depois. O texto livre do paciente nao e
gravado nem registrado em log, so a nota extraida.
"""
import json
import os
import re
from datetime import datetime, timezone

TABLE_NAME = os.environ.get("TABLE_NAME", "AR_TB_Pesquisas")
FAIXAS = {"CSAT": (1, 5), "NPS": (0, 10)}

try:
    import boto3
    from botocore.config import Config

    table = boto3.resource(
        "dynamodb",
        config=Config(connect_timeout=0.5, read_timeout=1,
                      retries={"mode": "standard", "total_max_attempts": 1}),
    ).Table(TABLE_NAME)
except ImportError:  # testes locais sem boto3
    table = None


def categoria_nps(nota):
    if nota >= 9:
        return "PROMOTOR"
    if nota >= 7:
        return "NEUTRO"
    return "DETRATOR"


def extrair_nota(texto, minimo, maximo):
    achado = re.search(r"\d+", texto)
    if not achado:
        return None
    nota = int(achado.group())
    return nota if minimo <= nota <= maximo else None


def _canal(contato):
    subtipo = (((contato.get("SegmentAttributes") or {}).get("connect:Subtype") or {})
               .get("ValueString", ""))
    if subtipo == "connect:WhatsApp":
        return "WHATSAPP"
    return contato.get("Channel") or "CHAT"


def _paciente(atributos):
    # P11 grava pacienteId; o P10 usava paciente_id.
    for chave in ("pacienteId", "paciente_id"):
        valor = str(atributos.get(chave, "")).strip()
        if valor:
            return valor
    return "VISITANTE"


def _resposta(status, status_p10, tipo):
    return {"status": status, "status_pesquisa": status_p10, "tipo": tipo}


def _log(contact_id, tipo, status):
    print(json.dumps({"evento": "pesquisa_registro", "contact_id": contact_id,
                      "tipo": tipo, "status": status}))


def _codigo_erro(erro):
    codigo = getattr(erro, "response", {}).get("Error", {}).get("Code", "")
    return codigo or type(erro).__name__


def lambda_handler(event, context):
    details = (event or {}).get("Details", {}) or {}
    contato = details.get("ContactData", {}) or {}
    parametros = details.get("Parameters", {}) or {}
    atributos = contato.get("Attributes", {}) or {}

    contact_id = str(contato.get("ContactId", "")).strip()
    tipo = str(parametros.get("tipo", "")).strip().upper()
    texto = str(parametros.get("nota", "")).strip()

    if tipo not in FAIXAS:
        _log(contact_id, tipo, "TIPO_INVALIDO")
        return _resposta("INVALIDO", "TIPO_INVALIDO", tipo)
    if not contact_id:
        # Antes gravava "sem-contact-id", o que misturava pesquisas de contatos diferentes.
        _log(contact_id, tipo, "SEM_CONTACT_ID")
        return _resposta("INVALIDO", "INVALIDO", tipo)

    minimo, maximo = FAIXAS[tipo]
    nota = extrair_nota(texto, minimo, maximo)

    item = {
        "contact_id": contact_id,
        "tipo": tipo,
        "valida": nota is not None,
        "canal": _canal(contato),
        "paciente_id": _paciente(atributos),
        "fila": str(atributos.get("intencao", "GERAL")),
        "registrado_em": datetime.now(timezone.utc).isoformat(),
    }
    if nota is not None:
        item["nota"] = nota
        if tipo == "NPS":
            item["categoria_nps"] = categoria_nps(nota)

    try:
        table.put_item(
            Item=item,
            # Grava se ainda nao existe, ou se o que existe e uma resposta invalida.
            ConditionExpression="attribute_not_exists(contact_id) OR valida = :falso",
            ExpressionAttributeValues={":falso": False},
        )
    except Exception as erro:
        if _codigo_erro(erro) == "ConditionalCheckFailedException":
            _log(contact_id, tipo, "JA_REGISTRADO")
            return _resposta("JA_REGISTRADO", "JA_REGISTRADO", tipo)
        print(json.dumps({"evento": "pesquisa_erro", "contact_id": contact_id,
                          "tipo": tipo, "tipo_erro": _codigo_erro(erro)}))
        return _resposta("ERRO", "ERRO", tipo)

    status = "REGISTRADO" if nota is not None else "INVALIDO"
    _log(contact_id, tipo, status)
    return _resposta(status, status, tipo)
