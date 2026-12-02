import os
import re
from datetime import datetime, timezone

import boto3

TABLE_NAME = os.environ.get("TABLE_NAME", "AR_TB_Pesquisas")
table = boto3.resource("dynamodb").Table(TABLE_NAME)

FAIXAS = {"CSAT": (1, 5), "NPS": (0, 10)}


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


def lambda_handler(event, context):
    details = event.get("Details", {})
    contato = details.get("ContactData", {})
    parametros = details.get("Parameters", {})
    atributos = contato.get("Attributes", {}) or {}

    contact_id = contato.get("ContactId", "sem-contact-id")
    tipo = str(parametros.get("tipo", "")).strip().upper()
    texto = str(parametros.get("nota", "")).strip()

    if tipo not in FAIXAS:
        print(f"Tipo de pesquisa invalido: {tipo}")
        return {"status_pesquisa": "TIPO_INVALIDO", "tipo": tipo}

    minimo, maximo = FAIXAS[tipo]
    nota = extrair_nota(texto, minimo, maximo)

    item = {
        "contact_id": contact_id,
        "tipo": tipo,
        "valida": nota is not None,
        "canal": contato.get("Channel", "CHAT"),
        "paciente_id": str(atributos.get("paciente_id", "VISITANTE")),
        "fila": str(atributos.get("intencao", "GERAL")),
        "registrado_em": datetime.now(timezone.utc).isoformat(),
    }
    if nota is not None:
        item["nota"] = nota
        if tipo == "NPS":
            item["categoria_nps"] = categoria_nps(nota)

    try:
        table.put_item(Item=item)
    except Exception as erro:
        print(f"Erro ao gravar pesquisa {tipo}: {type(erro).__name__}")
        return {"status_pesquisa": "ERRO", "tipo": tipo}

    status = "REGISTRADO" if nota is not None else "INVALIDO"
    print(f"Pesquisa {tipo} gravada com status {status}")
    return {"status_pesquisa": status, "tipo": tipo}
